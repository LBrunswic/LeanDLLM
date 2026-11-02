# v5e post-mortem — `[S43f]`, the first v5e pilot · 2026-10-12

> *Analysis report. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, emits
> a stage report or rewrites a campaign artifact. Every figure names the artifact it was reduced from.
> All new artifacts are under `/data/scmd/data/s43f_v1/postmortem/` on node1, and the scripts that
> produced them are committed beside this file in `tools/measure/v5e_postmortem/`. Times are UTC.*

## 0 · Bottom line

1. **D7 = `none`, and the result does not depend on how the campaign is scored.** Both named-core
   arms lose to `none` at both seeds. The two-seed mean paired gain in complement pass@32 is
   **−0.0226 for `lean_core`, 95% CI [−0.0331, −0.0122]**, and **−0.0245 for `top100`, CI [−0.0347,
   −0.0144]**. The signed rule needs a positive gain at both seeds. Both arms are significantly
   *worse*, not merely not better (§2).
2. **The record says something different: `score/` reads D7 as "UNREAD".** That is a scorer-invocation
   defect, not a data defect. `v5e-score` was run without `--population` and without `--r9`, so it
   failed `population_sha` because the population was rebuilt from the draws with `final=False`. It
   also failed every `r9.*` validity check, because with no file every arm counts as out of band. The
   draws' population sha equals the committed one exactly. Rescored into a scratch directory with the
   committed fixture and a re-derived R9 file, every validity row passes, D7 reads "qualifying arms
   []", and no number moves (§2.2). **The full score's rc=1 was logged Sun 11 Oct 15:28:47Z and nobody
   acted on it.**
3. **The absolute level is set by the sampler more than by the model.** About **two thirds of
   complement draws fail on syntax** before Lean judges them: 41.0% do not decode and 26–28% fail to
   parse. 92% of the decode failures are a cst2k template hole filled by a non-name token (§3.2).
   X-064 measured that committing one token per step cuts syntax failure to 0.125–0.154 and roughly
   triples pass@1. At equal compute that gain was not significant at M0's 32 draws: +0.036 [−0.00005,
   +0.072] pooled.
   **Update 17:30Z — `l1seq160`'s first 200 targets (§4b).** With early exit, the sequential sampler
   costs 4–8× per draw, not 15–18×.
   - It lifts complement pass@32 for every arm: `none` 0.122 → 0.215.
   - It wins for `none` at most matched compute budgets.
   - **The D7 ranking holds under it:** `lean_core` − `none` is −0.051 [−0.096, −0.006] at pass@32.
4. **What the model solves is short.** Gold proofs of solved targets have a median of 4 words, 7
   tokens and 2 pointers; never-solved ones 15 words, 30 tokens and 5 pointers. The solve rate is 84%
   for 1–8 gold tokens, 27% for 9–16 and ≈1% beyond. **92% of accepted complement draws are term
   proofs citing a BASE pointer.** Automation-only proofs are 4.3% of accepted draws. The model does
   cite BASE when it succeeds, but no control shows that it *selects* from BASE (§5).
5. **Training did its job; evaluation is where the campaign leaked.** All six runs reached 100 epochs,
   and none overfits: held-out loss is at its minimum by epochs 90–95. Complement pass@32 is still
   rising at epoch 100, +0.040 from epoch 50 for `none`. The operational losses were the queue
   timeouts set from a design estimate (a recorded lesson repeated almost verbatim), the batch-64 OOM
   (≈19 idle card-hours, ≈+9 h on the headline), a skipped score step, the missing scorer flags, and
   a headline that sat unread for ≈26.5 h (§6).
6. **Two records are wrong and should be corrected.**
   - Seeds 1 and 2 of each arm started from **identical weights**: `init_seed = 0` is never fed by
     the run seed. The [S43f] report §1.0 says the seeds differ in initial weights.
   - D7's committed state is "UNREAD" when the substance is a clean `none` (§9).

---

## 1 · What `[S43f]` was for

**D7, the named core.** A core constant gets its own vocabulary row: it can be written by name
anywhere and is never a `BASE` slot. Every other constant is reachable only through a slot pointer.
`[S43f]` settles D7 with three arms that differ in `n_core` alone:

| arm | `n_core` | which constants |
|---|---|---|
| `none` | 0 | none: every constant goes through BASE. This is the default a core arm must beat. |
| `lean_core` | 164 | lean4-package constants referenced in ≥ 0.1% of training rows |
| `top100` | 100 | the 100 constants training proofs write most often |

Each arm ran 2 seeds × 100 epochs on pilot-40M at the v5e geometry (2+9, K 128, Lt 1,024 / Ly 512),
on view `545a1e67…` with cst2k (V_tok 2,560). The objective was MDLM with an eos terminator and pad
weight 0.1. Draws used the pinned `ConfidenceSampler` (32 steps, T 0.7), 160 draws per target at
epoch 100, on 1,000 seeded test targets. Verification ran in kernel mode at release-b5.

**The signed rule** (`[S43f.thresholds]` on `corpus/v5e`, signed 2026-10-04, re-signed 2026-10-07 as
BD-033). An arm qualifies iff its mean paired pass@32 gain over `none` on the ambient floor's
complement is > 0 at **both** seeds **and** the 95% target-bootstrap CI of the two-seed mean excludes
0. D7 is `none` if no arm qualifies.

**Consequences, as recorded before the result.**
- A winning core would have ridden into the main-150M scale-up on the v5e full corpus, with a matched
  AR baseline kept for the pass@32+ successor of R4. It would also have reshaped X-062, for example
  to "foundation ∪ winner".
- `none` keeps the default. Either way, the D1–D7 dynamic-vocabulary redesign and `locals_dense`
  land after the pilot (BD-019, BD-020).
- *Name collision:* that D1–D7 is a different numbering from the provisional defaults D1–D13 of which
  this D7 is one.

**No prior was recorded.** There was no predicted gain, no MDE and no power statement for `[S43f]`.
The nearest resolution figure is X-056's 0.021 (2 SE of complement pass@32 on heldout600). v5e's
realised CI half-width is ≈0.010, and it carries evaluation noise only (see §2.3). The two `none`
seeds differ by 0.008 at pass@32.

---

## 2 · The decision record

### 2.1 · The headline

From `/data/scmd/data/s43f_v1/score/SUMMARY.json` (sha256 `20f0da4b…`), epoch 100, EMA weights, on
the complement of the ambient floor. The floor closes 119/1,000 targets; the complement is the other
881.

| arm | seed | pass@1 | pass@32 | pass@128 | ever solved | paired gain vs `none` (pass@32) |
|---|---|---|---|---|---|---|
| none | 1 | 0.0348 | **0.1025** | 0.1352 | 124 | — |
| none | 2 | 0.0345 | **0.1102** | 0.1411 | 129 | — |
| lean_core | 1 | 0.0289 | 0.0895 | 0.1170 | 107 | −0.0130 |
| lean_core | 2 | 0.0274 | 0.0780 | 0.1098 | 101 | −0.0322 |
| top100 | 1 | 0.0265 | 0.0808 | 0.1059 | 97 | −0.0217 |
| top100 | 2 | 0.0285 | 0.0828 | 0.1137 | 105 | −0.0273 |

| arm | two-seed mean gain | 95% CI (10,000 target resamples, seed 20261004) | qualifies |
|---|---|---|---|
| lean_core | −0.0226 | [−0.0331, −0.0122] | no |
| top100 | −0.0245 | [−0.0347, −0.0144] | no |

Over all 1,000 targets, `none` seed 2 reads pass@32 0.1777 and pass@128 0.2106.

### 2.2 · Why the record says "UNREAD", and the rescore

Both `score/` and `score-headline/` give `eval.s43f_d7` = *"UNREAD — validity not met:
['population_sha', 'r9.lean_core', 'r9.none', 'r9.top100']"*. The mechanism, at checkout
`~/LeanDLLM-v5e-train` @ `4e68c2c`:

- **The calls.** `/data/scmd/pm/orch-s43f-verify-v2.sh:62` (score-headline, re-run by hand at 10:32Z)
  and `:67` (score/) pass neither `--population` nor `--r9`. Both flags exist at
  `scmd/eval/v5e_cli.py:517-519`.
- **The population.** With no `--population`, `v5e_cli.py:391-397` rebuilds the population from the
  draws with `final: False`. `v5e_score.py:223` then requires `final`. The rebuilt sha is
  `6d09b412…` — **exactly** the committed `test1000_population_sha`. The committed fixture
  `tests/fixtures/eval_populations_v5e.json` is `final: true` (committed at `0144502`, before launch).
- **R9.** With no `--r9`, `v5e_cli.py:405` passes `{}`, and `v5e_score.py:273` marks every arm out of
  band.
- **Why nobody noticed.** The printout truncates the sha to 40 characters (`v5e_cli.py:414`), so the
  row read `6d09b412…bf0f == 6d09b412…c5` — a missing flag that looks like a mismatch. The full
  score's rc=1 (from `v5e_cli.py:430`) was logged at `/data/scmd/pm/orch-s43f-verify.log`, 15:28:47Z,
  and nothing read it.

**R9 at construction was never recorded for the six runs.** It means the pointer-head calibration
`Scmd._calibrate_pointer` performs at build time (`scmd/model/scmd.py:795-814, 930-1000`), against
the band in `[S9.thresholds]` (`config/gates.toml:2131-2134`):

- pointer mass in [0.5, 2.0] × K/(V_out+K);
- argmax rate in [2e-4, 0.30].

`tests/unit/test_model_v5e_tiers.py:217` asserts that band per arm and passed in the launch suites,
but it records no numbers. RV-03 gives post-geometry values for two arms, in prose only. The
`R9_LO/R9_HI = 0.2/5.0` in `tools/measure/v5e_emission*.py` is a different R9: training-time emission
measured relative to gold.

Construction is deterministic (explicit CPU generator, `init_seed = 0`) and `scmd/model` is
byte-identical between the launch commit `8d89663` and `4e68c2c`. So it was re-derived on CPU
(`tools/measure/v5e_postmortem/r9_at_construction.py` → `postmortem/r9_at_construction{,.provenance}.json`):

| arm | V_out | mass | band | argmax rate | in band |
|---|---|---|---|---|---|
| none | 2,560 | 0.047652 | [0.0238, 0.0952] | 0.048828 | yes |
| lean_core | 2,724 | 0.044936 | [0.0224, 0.0898] | 0.044922 | yes |
| top100 | 2,660 | 0.045947 | [0.0230, 0.0918] | 0.046875 | yes |

`none` and `lean_core` reproduce RV-03's prose to four decimals. Parameter counts match the runs' own
records.

**Rescore** into `postmortem/score-rescored/` (rc = 0; `score/` and `score-headline/` untouched):

- `population_sha` changes fail → pass.
- D7's source changes from "UNREAD …" to "qualifying arms []". The value stays `none`.
- `eval.s43f_heldout600_continuity` is now emitted: 600 held-out, 546 in view, all test-side, 23
  inside test1000.
- Every other row is unchanged, and `per_target.jsonl` is byte-identical.

**Caveat:** the R9 file is a re-derivation, not a launch record.

### 2.3 · Robustness

- **Draw count.** The rule's comment says "from 64 draws each". It predates the 2026-10-05 pass@128
  amendment that raised headline draws to 160, and the scorer used all 160. Recomputed on the first 64,
  the last 64 and 20 random 64-subsets, D7 is `none` every time. The best gain of any arm at any seed
  is −0.0058, and the largest CI upper bound is −0.0088
  (`postmortem/decision_robustness.json`, sha `ddba36b1…`).
- **The CI does not carry training variance.** It resamples targets, not training runs. Worse, the
  two seeds share initial weights: the run seed never reaches `init_seed`
  (`scmd/model/scmd.py:243, 803`; `build_model` in `scmd/train/run.py` passes no seed). So the
  two-seed design samples data order and noise only. This does not threaten the outcome, since every
  arm×seed gain is negative and both seed pairs sit beyond `none`'s own seed spread. But no `[S43f]`
  interval should be quoted as a run-to-run interval.

### 2.4 · Required measurements with no row (11 of 42)

| key(s) | why |
|---|---|
| `eval.s43f_r9_in_band.{none,lean_core,top100}` | **No producer.** `--r9` is consumed as validity input only and never emitted as a row. The gap is recorded at `tests/unit/test_eval_v5e_score.py:218` and `test_gate_key_producers.py:147`. |
| `eval.s43f_deps_removed_ratio.{3 arms}` | Never drawn. `V5eSource.from_host` refuses every ablation (`scmd/train/v5e.py:531-532`). Signed report-only. |
| `eval.s43f_heldout600_continuity` | A producer exists, but it reads the fixture, which `score/` was not given. The rescore emits it. |
| `train.s43f_{nelbo_final,unanchored_rate,placement,days_per_run}` | No producer (`KNOWN_UNSATISFIABLE`, `test_gate_key_producers.py:155-158`). The raw material exists in each run's `metrics.jsonl` and `s43f_v1/heldout/`. |

---

## 3 · Why the model scores what it scores

Everything in this section is from `postmortem/anatomy.json` (sha `aff3451a…`, script
`tools/measure/v5e_postmortem/anatomy.py`, which takes ≈4 s). The join reproduces the scorer exactly:

- 0 per-target `[n,c]` mismatches against `score/per_target.jsonl`;
- all six pass@32 values to 6 decimals;
- the headline counts: accepted 82,592 / decode error 363,618 / rejected 513,788 / unverified 2.

### 3.1 · The funnel at epoch 100

Complement (881 targets), both seeds pooled per arm, 281,920 draws per arm:

| arm | decode error | decodable | distinct texts | rejected (share of draws) | accepted (share of draws) | distinct accepted |
|---|---|---|---|---|---|---|
| none | 0.401 | 168,742 | 141,024 | 0.564 | 0.0346 | 624 |
| lean_core | 0.410 | 166,433 | 139,526 | 0.562 | 0.0281 | 506 |
| top100 | 0.419 | 163,688 | 138,360 | 0.553 | 0.0275 | 479 |

**Rejection classes**, as a share of all complement draws over the six runs. Classified by an explicit
regex table over Lean's message, kept in `anatomy.json` → `meta.reason_regex_table`.

| class | share | what it is |
|---|---|---|
| parse_other | 0.149 | |
| type_mismatch | 0.114 | |
| unknown_tactic | 0.064 | a name or local written where a tactic belongs |
| truncated_proof | 0.058 | the audit `#eval` lands inside an unfinished proof |
| tactic_failed | 0.040 | |
| unsolved_goals | 0.040 | |
| unknown_constant_or_field | 0.038 | |
| tactic_keyword_as_term | 0.023 | e.g. `rw` in term position |
| underdetermined, unknown_local, structure_or_pattern, instance, timeout, other | 0.034 together | |

**By group:**

| group | share of draws |
|---|---|
| syntax (parse) | 0.26–0.28, i.e. 47% of rejections |
| elaboration | ≈0.14 |
| proof search | ≈0.08 |
| name resolution | ≈0.05 |

**Decode plus parse is ≈0.66 of complement draws.** That agrees with X-064's independent 0.644 /
0.676 on 200 targets. Nothing was refused by the text guard or the axiom audit at epoch 100.

On the 119 floor targets the same model decodes far more often (decode error 0.13–0.16) and accepts
48–52% of draws.

### 3.2 · What a decode error is

The decoder (`scmd/tok/cst/decode.py:ids_to_symbols`, via `decode2.decode_proof` ← `V5eSource.decode`)
expands 540 of the 2,560 cst2k tokens as **templates with holes**. Each hole takes the next id, which
must be a name: a pointer, a core token, `⟨self⟩` or a local. Pooled over the complement at epoch 100:

| sub-cause | share of decode errors | share of draws |
|---|---|---|
| a hole filled by an ordinary token | ≈92% | 0.35–0.41 |
| a template as the last id before `<eos>` | ≈7% | ≈0.029 |
| a special token in the text | < 0.01% | — |

The pointer-error path (a pointer to an empty slot) never fires.

**What fills the hole instead of a name:**

| filler | share |
|---|---|
| punctuation or a keyword | 42% |
| another template | 24% |
| the space key | 18% |
| a layout token | 12% |

The single template `,␣□` (a comma-separated name list) is 17% of the fillers and 52% of the
end-of-proof cases. The model writes a list separator and then skips the name.

**Decode error grows with sampled length:**

| sampled length (tokens) | 1–8 | 9–16 | 17–32 | 33–64 | 65–128 |
|---|---|---|---|---|---|
| decode error | 0.105 | 0.34 | 0.48 | 0.61 | 0.67 |

**Draws are far longer than gold.** At epoch 100, 21–30% of complement draws run to 256–511 tokens
and up to 4.7% fill the whole 512-token window without `<eos>`. Only 3.5% of gold proofs are that
long: the gold median is 20 tokens and the mean 52.5. The eos terminator ended *some* runaway
generation — 30% of draws never emit `<eos>` at epoch 16 — but not the long tail.

**Decode error does not fall with training.**

| arm | e16 | e50 | e100 |
|---|---|---|---|
| none | 0.428 | 0.337 | 0.401 |
| lean_core | 0.351 | 0.339 | 0.410 |
| top100 | 0.373 | 0.342 | 0.419 |

It falls from epoch 16 to 50, then rises again to epoch 100 in every arm, while pass@k keeps
improving. Epochs 16 and 50 were drawn at 64 per target, so read this as a direction, not a curve.

**Reading.** This is the parallel-commitment failure that X-064 attacked. The 32-step
`ConfidenceSampler` commits several positions per step independently, so a hole and its filler are
chosen without seeing each other. The stop clause could not see it, because it reads teacher-forced
pointer emission (0.666–0.715, pass). The one sampled reading before the result — pointer share 0.038
against gold 0.12 at epoch 9, with 9–13 of 20 draws undecodable (`4e68c2c`) — was recorded and,
correctly under the pre-registration, not acted on.

### 3.3 · What is solved

Solved means at least one accepted draw in any of the six runs: 182 targets solved, 699 never
(gold verifies on 697 of those 699).

**Gold proofs, solved vs never solved:**

| gold proof | solved, median | never solved, median |
|---|---|---|
| words | 4 | 15 |
| tokens | 7 | 30 |
| pointers | 2 | 5 |
| tactics | 0 | 2 |
| BASE slots | 50 | 62 |

**Solve rate:**

| by gold length (tokens) | 1–8 | 9–16 | 17–64 | > 64 |
|---|---|---|---|---|
| solve rate | 84% | 27% | ≈1% | 0 |

| by gold pointers | 1 | 2–3 | 4–7 | 8+ |
|---|---|---|---|---|
| solve rate | 64% | 31% | 3% | 0 |

| by proof style | term | tactic, 1 | tactic, 2 | tactic, 3–5 | tactic, 6+ |
|---|---|---|---|---|---|
| solve rate | 36.9% | 34% | 9.6% | 0.7% | 0 |

Tactic proofs overall solve at 10.7%.

**Accepted draws:**
- Mean ≈5 tokens, carrying 1.1–1.5 pointers.
- Acceptance is 18% for draws of 1–8 tokens, 0.8% for 9–16, and ≈0 beyond.
- 94.2% are term proofs, then `simp` 4.2%, `apply` 0.9%, `rw` 0.5%.
- **92% are a term proof citing a BASE pointer.** Automation-only proofs (≤ 2 tactics from simp,
  aesop, omega, decide, rfl …) are 16.2% of distinct accepted proofs but only 4.3% of accepted draws,
  and almost all of them still cite a pointer.
- In `none`, 99.96–99.98% of accepted draws cite at least one BASE pointer.
- ≈57% of distinct accepted proofs equal the gold proof up to whitespace (179/315 for `none` seed 1).

**Reading.** The model is a competent **short-term-proof completer**. Where it succeeds, it names the
right one or two premises from a 128-slot BASE — accepted draws carry the gold pointer count in over
99% of cases. It cannot yet sustain a proof past ~16 tokens through the 32-step sampler.

### 3.4 · Learning curve

| run | pass@32 e16 | e50 | e100 |
|---|---|---|---|
| none s1 | .019 | .063 | .102 |
| none s2 | .028 | .069 | .110 |
| lean_core s1 | .017 | .058 | .089 |
| lean_core s2 | .023 | .064 | .078 |
| top100 s1 | .024 | .055 | .081 |
| top100 s2 | .022 | .058 | .083 |

- **pass@k has not saturated.** For `none`, epoch 50 → 100 added ≈+0.040, about the same as 16 → 50
  (+0.041/+0.044). The per-epoch gain has roughly halved but not flattened, and pass@1 more than
  doubled from epoch 50 to 100 (0.015 → 0.035).
- **Held-out loss has flattened:** −0.0005 to −0.0008 over the last 10 epochs for `none`, best epoch
  90–95.
- This is the S16-era warning again, in v5e: **held-out NELBO stops ranking checkpoints before
  verified pass@k does.**

---

## 4 · Why the core arms lose

Paired per target, pass@32 on the complement (`anatomy.json` → `paired_vs_none`, `emission`).

**Exclusive solves:**

| | lean_core s1 | lean_core s2 | top100 s1 | top100 s2 |
|---|---|---|---|---|
| `none` solves, core does not | 40 | 47 | 47 | 42 |
| core solves, `none` does not | 23 | 19 | 20 | 18 |

Between the two seeds of one arm, exclusive solves run 22–34 in each direction and are roughly
symmetric. The core-vs-`none` asymmetry is beyond that.

**What the loss is made of:**
- **It is not concentrated where gold uses a core constant.** That share is the same among
  `none`-only targets as among all `none`-solved ones (≈ 8–11 of 40–47 against 22–27 of 124–129).
  Split by target, `lean_core`'s −0.0226 is −0.0162 from 577 targets without a core constant and
  −0.0064 from 304 with one. In *relative* terms the core-using targets lose more: −32% against −19%.
- **It sits at the short, solvable end:** gold proofs with 1–3 pointers and ≤ 11 words. Targets with
  4+ pointers score ≈0 in every arm. Term-proof targets carry −0.0176.
- **It is half rate and half breadth.**
  - −0.0128 comes from lower rates on targets both arms solve.
  - −0.016 comes from `none`-only targets, offset by +0.006 from core-only ones.

**The arm-level rates:**
- **Decode error does not explain it.** It is inconsistent across seeds: `none` 0.381/0.422,
  `lean_core` 0.412/0.407, `top100` 0.442/0.397.
- **Acceptance among decodable draws does.** It is lower in both core arms: `none` 0.056/0.060,
  `lean_core` 0.049/0.046, `top100` 0.048/0.047.

**The core tokens themselves:**
- **Where gold needs a core constant**, the constant is never in the core arm's BASE, by construction.
  - Only 30% (`lean_core`) and 35–40% (`top100`) of draws on those targets contain any core token.
  - Draws without one verify at 0.02–0.06%.
  - Draws with one verify at 3.9–5.2%, above `none`'s 2.4–2.7% on the same targets.
- **Where gold needs none**, the arm still emits a core token in 8.9% (`lean_core`) and 14–16%
  (`top100`) of draws, and those draws verify at ≈0%.
- **Removing those draws does not close the gap:** `lean_core` seed 1 goes 0.116 → 0.116 against
  `none`'s 0.130 on the same no-core targets. The remainder is breadth: the same per-draw success
  spread over fewer targets.
- The core arms emit ≈4.1–5.2 pointers per draw against 7.7 in gold. Gold pointer share is 14.7% under
  `none` against 13.2% / 12.4% under the core arms.

**Two hypotheses.** Neither is tested, and each has a cheap test that needs no sampling:

- **H-A — the core-token decision is miscalibrated.** A vocabulary row has no slot statement to
  condition on, so the model under-produces needed core tokens (≈70% missing) and over-produces
  unneeded ones (9–16%). It explains the core-constant targets' loss, not the no-core targets'.
  - *Test:* teacher-forced core-token precision/recall on the 1,000 held-out rows, with the machinery
    of `v5e_draw.pointer_emission`.
- **H-B — moving frequent constants into the vocabulary weakens the pointer/premise policy as a
  whole.** It is consistent with the deficit persisting on core-free draws of no-core targets, the
  lower gold pointer share, and frequent single collapsed wrong modes, e.g. one wrong
  `Ideal.IsTwoSided.mul_mem_of_left x₃` repeated in 79 draws. The vocabulary rows compete with the
  pointer head, which is R9 at training time rather than at construction.
  - *Test:* teacher-forced pointer top-1 / MRR at gold pointer positions on no-core held-out rows,
    epoch 100, across arms. The `ptr/*.json` records exist for epoch 16 only.

A third candidate — the core arms remove a BASE-presence cue — is weak for `lean_core`: in `none` a
`lean_core` constant in BASE is cited 6.6% of the time against 10.9% for others. It is moderate for
`top100`: 23.5% against 9.3%.

**What this means for X-062** (the 401-constant foundation core, [S43g] drafted and unsigned).
- 118 of `lean_core`'s 164 constants are in `foundation`, and `lean_core` lost significantly.
- X-062's own document says its prediction is not withdrawn by D7 = `none`, and the mechanism it
  argues — grounding — is not what §4 measured.
- But H-A and H-B both predict that a *larger* static core loses *more*. Both are testable in an hour
  of CPU on existing checkpoints, before two pilot runs are spent (§10, action 3).

---

## 4b · The sampler re-read — `l1seq160`, first 200 targets (added 17:30Z)

`l1seq160` re-draws `[S43f]`'s seed-1 epoch-100 checkpoints for all three arms, n = 160 per target.
It compares two samplers on the **same card**, chunk by chunk:

- **`l1seq`:** X-064's sequential sampler with the level-1 syntax constraint — 512 steps, one token
  per step, early exit;
- **`orig`:** `[S43f]`'s pinned 32-step `ConfidenceSampler`.

The first 200 targets (the X-064 M0 set, all on the floor's complement) were scored at **17:03Z
today**:

- 110 targets were drawn on the RTX 5080s and 90 on the RTX 4090s.
- 2 candidates out of 97,057 are unverified. The two verifier stalls cost time, not verdicts.

Source: `/data/scmd/data/x064/passk_variants.json` → `l1seq160` (written by
`x064_draws/l1seq160/score_l1seq160.py`). This is report-only and one seed: the signed rule fixes the
sampler, so none of it re-reads D7.

**1. The sampler is worth more than any core arm cost.** Complement, pooled over cards; the gain is
the within-card paired difference with a 95% target bootstrap.

| arm | pass@32 `orig` → `l1seq` | gain [CI] | pass@128 `orig` → `l1seq` | pass@1 `orig` → `l1seq` | ever solved |
|---|---|---|---|---|---|
| none | 0.122 → **0.215** | +0.093 [+0.050, +0.137] | 0.150 → **0.242** | 0.046 → 0.144 | 31 → 49 |
| lean_core | 0.114 → 0.164 | +0.050 [+0.017, +0.086] | 0.149 → 0.199 | 0.037 → 0.111 | 31 → 41 |
| top100 | 0.105 → 0.180 | +0.075 [+0.033, +0.120] | 0.128 → 0.205 | 0.035 → 0.119 | 26 → 42 |

**2. The D7 ranking does not depend on the sampler, and the core penalty is, if anything, larger
under `l1seq`.** Arm minus `none`, complement, pooled within card:

| sampler | lean_core − none @32 | top100 − none @32 | lean_core − none @128 | top100 − none @128 |
|---|---|---|---|---|
| `l1seq` | **−0.051 [−0.096, −0.006]** | −0.034 [−0.083, +0.016] | −0.043 [−0.094, +0.009] | −0.037 [−0.090, +0.016] |
| `orig` (same card) | −0.008 [−0.031, +0.014] | −0.013 [−0.046, +0.019] | −0.009 [−0.037, +0.019] | −0.022 [−0.064, +0.020] |

- The `orig` differences on these 200 targets are smaller than `[S43f]`'s seed-1 complement figures
  (−0.013 / −0.022 on 881 targets), and their intervals cover 0. That is expected at a quarter of the
  targets and one seed.
- Under `l1seq`, every point estimate is negative, and `lean_core`'s pass@32 interval excludes 0.
- By card the picture is mixed: the 5080 chunks carry most of the penalty (`lean_core` −0.070
  [−0.133, −0.010]), the 4090 chunks little (−0.026 [−0.092, +0.038]). Per-card intervals are wide
  at 90–110 targets.
- **Reading:** removing the syntax failures does not rescue the named core. Consistent with §4's
  H-A/H-B, the core arms lose on *what* they write, not on whether it parses.

**3. Equal compute: sequential now wins for `none`, which X-064's M0 could not show.**
- With early exit and shared memory, `l1seq` costs **4.2–7.6× per candidate** (`none` 4.16× on a
  4090, 6.06× on a 5080), down from M0's 14.8–17.9×.
- At matched seconds per target, `none` gains on both card types at small budgets:
  - `l1seq`@1 vs `orig`@4–6: +0.066 [+0.025, +0.116] on the 4090s and +0.065 [+0.030, +0.105] on the
    5080s;
  - `l1seq`@16 vs `orig`@97 on the 5080s: +0.079 [+0.023, +0.137].
  - At the 4090s' largest budget (`l1seq`@16 vs `orig`@67) it is +0.040 [−0.016, +0.099].
- For the core arms the matched-compute differences are mostly not significant. Source:
  `passk_variants.json` → `l1seq160.compute_matched_samecard`.

**What this changes.**
- §0 item 3's "at equal compute not yet significant" was M0's 200-target, 32-draw figure. For `none`
  at n = 160 it is now significant at most matched budgets.
- The 1,000-target result (draws due Tue) is the one to quote. The 200 here are the M0 set, which
  X-064 also used to choose the sampler, so they are not a fresh sample.

---

### 4c · The sampler re-read at 1,000 targets (`l1seq160_1000`, scored 2026-10-13 12:13Z)

This read covers all 1,000 test targets, so it is no longer the M0 set X-064 used to pick the
sampler.
- Seed 1, epoch 100, n = 160, the 881 complement targets.
- Each chunk was drawn with both samplers on ONE card: 450 targets on RTX 5080s, 550 on RTX 4090s.
- Source: `/data/scmd/data/x064/passk_variants.json` → `l1seq160_1000`.
- Report-only; the signed rule fixes [S43f]'s sampler.

| arm | pass@32 `orig` → `l1seq` | gain [CI] | pass@128 | pass@1 | ever solved |
|---|---|---|---|---|---|
| none | 0.1025 → **0.2254** | +0.123 [+0.102, +0.144] | 0.135 → **0.264** | 0.035 → 0.147 | 124 → 239 |
| lean_core | 0.0895 → 0.1947 | +0.105 [+0.087, +0.125] | 0.117 → 0.232 | 0.029 → 0.111 | 107 → 210 |
| top100 | 0.0808 → 0.1926 | +0.112 [+0.092, +0.132] | 0.106 → 0.228 | 0.027 → 0.112 | 97 → 206 |

Arm minus `none`, pass@32, same card:

| sampler | lean_core − none | top100 − none |
|---|---|---|
| `l1seq` | −0.031 [−0.052, −0.010] | −0.033 [−0.056, −0.009] |
| `orig` | −0.014 [−0.026, −0.002] | −0.021 [−0.034, −0.007] |

**The D7 reading is robust to the sampler.** Both intervals exclude 0 under both samplers.

**Equal compute settles it.** `l1seq` costs 3.9–5.5× per candidate, and it still wins at every
matched budget on both card types.
- `none`: `l1seq`@1 vs `orig`@4 is +0.099 [+0.077, +0.121] on the 4090s. `l1seq`@16 vs `orig`@63–72
  is +0.088.
- The core arms gain +0.048 to +0.090.

So §10's action 6 condition is met: **adopt `l1seq` (sequential + early exit) as the default v5e
sampler** for campaigns pre-registered from now on. `[S43h]` keeps its signed headline sampler and
reads `l1seq` beside it, as signed.

## 5 · What v5e can and cannot claim

- **There is no reference arm.** v5e has no matched AR arm (none exists on any v5e branch;
  `matched_ar()` was deferred to the post-D7 scale-up) and no `deps_removed` control (never drawn;
  the source refuses ablations). The floor is the only reference.
- **C1** (selection over a presented set) **cannot be addressed.** Accepted proofs cite BASE pointers,
  but that shows the output space works, not that the model chooses among 128 slots better than
  chance or than an AR model.
- **C2** (repetition tolerance): the non-comparative half is **consistent**. There is no held-out
  overfit at 100 epochs, and pass@k is still rising. The comparative half — AR saturating sooner — is
  untested.
- **C3** (repair): not tested.
- **The verifier has no BASE-admissibility check** (`doc/v5e-eval-2026-10-04.md` §1: a text guard
  plus an axiom audit). Names reach a proof only through pointer, core or self ids, so a constant
  outside BASE cannot be *written*. A tactic such as `simp` or `aesop` still reaches the whole
  environment, exactly as the floor's battery does. Automation-only accepted draws are 4.3%, so this
  bounds rather than invalidates the headline.
- **The earlier pilots cannot be compared with v5e.** v5e complement pass@32 is 0.10–0.11. The
  corpus_v2 pilot reads 0.1027 on its 147-target complement (C1 sampler) and 0.0706 on heldout600's
  502. They differ in:
  - targets (23 of heldout600 are in test1000);
  - floor (0.119 against 0.265 / 0.163);
  - verifier semantics (no admissibility stage) and Lean pin;
  - BASE presentation (types only, randomised locals);
  - output space and sampler.

  "Same order of magnitude" is the most that can be said. The only diffusion-vs-AR evidence in the
  project is still S17's, and it reads against SCMD.

---

## 6 · Operations: what it cost

Launch (07 Oct 15:15Z, relaunch at `85c2523`) to full score (11 Oct 15:28Z) was **97.3 h**.

| phase | cost | against estimate |
|---|---|---|
| preparation (stage ids → launch) | 10-04 11:55 → 10-07 14:08, ≈3.1 d | — |
| training | ≈2.8 d wall, **≈14.9 card-days** (including dark gaps), plus ≈6 card-h lost at first launch | ~12 card-days estimated (BD-033): **+24%** |
| draws | **≈88 card-h** | ~67 h: **+32%** |
| held-out loss | 4.3 h on third | — |
| verification (node1 CPU) | 12.5 h, of which the headline took 8.2 h; plus ≈1.1 h redone and 3 h 50 m of orphaned workers | — |

Per-run cost was 2.03–2.11 d on the 4090 against 1.5 d estimated, and 2.21–2.67 d on the 5080 against
2.0 d.

### Defects, in cost order

| # | defect | evidence | cost |
|---|---|---|---|
| 1 | **Batch-64 OOM during draws.** Target 11 of e50 `none` s1 on ws-rtx4090 allocated 21.67 GB and asked for 2.16 GB more. The dry run was CPU-only and the draw smoke was 5 targets × n=4, so batch 64 never ran at full shape. It recurred in X-064 (`--oom-halve`, `d0b51c7`). | `orch-s43f-draws-node1.log` 23:21 Fri → 09:07 Sat | **≈19 idle card-h; headline ≈+9 h** |
| 2 | **Two headline arms verified slowly** (2.9 h and 3.0 h, 12 bisects each, against ≈0.5 h for the others). The ETA basis "~0.025 s each" did not hold. | `orch-s43f-verify.log` | headline ≈+5 h |
| 3 | **Queue `timeout_s` set from a design estimate.** It used ≈512 ms/step on a 4090, from a 5080 × 0.735 factor; the measured factor is ≈0.89. The measured 694–913 ms/step was committed at `4295cef` 47 h before the first kill, and no timeout was re-derived. Three kills. | `d06cf8d`, `4295cef`, queue `-r2` files | ≈5.5 card-h, 2 × 2.6 h dark; off the critical path (absorbed by #1) |
| 4 | **First-launch failures.** `MfuAboveOne` fired twice (the third fix to the same FLOP counter), and torch 2.10 Inductor failed on the bucketed graphs. The 4090 production env was never exercised before launch. | `e6af650`, `85c2523` | ≈1.4 h × 4 cards |
| 5 | **Orphaned oracle scopes**: restarting the unit does not stop them. | `orch-s43f-verify.log` 04:12 Sun | 3 h 50 m CPU |
| 6 | **The verifier's `continue 4` skipped the score step.** It was added at 00:28 Sun as the headline-first fix. | `orch-s43f-verify.sh:55` | 23 min, caught by hand |
| 7 | **`v5e-score` run without `--population` / `--r9`**, and rc=1 unread (§2.2). | `orch-s43f-verify-v2.sh:62,67`; log 15:28:47Z | 2 CPU-min to fix; ≈22 h unfixed |
| 8 | **The headline sat unread ≈26.5 h.** It was written 10:33Z Sun. The report's last update was 09:41Z (`1a636cc`), the holder moved to the case dashboard and X-064, and the role heartbeat was 35 h stale at 12:49Z Mon. | `doc/s43f-report-2026-10-10.md` still says "as of Sat 16:20Z" | a decision ≈1 day late |
| 9 | **The draw launcher's trainer check matched its own ssh command line.** | `orch-s43f-draws-ws4090.log` 22:34 Fri | ≈37 min, net 0 |
| 10 | **Uncommitted code produced reported figures.** `/data/scmd/pm/v5e_heldout_loss.py` and `s43f_arm_passk.py` are in no git history. | — | reproducibility |
| 11 | **Provenance and register.** Epoch-16 ptr records name `8d89663`, not `85c2523`, flagged at `93f2a28` and never investigated. Campaign commits read `S38(runs)` because the hook caps the stage regex. The register is split across five branches, and **X-063 means two things** (the register's "[S43f] evaluation" against commit `0285070`'s "syntax-aware decoder"). | `93f2a28`, `48c27af` | — |

---

## 7 · Lessons already on record, repeated

| defect | the earlier record |
|---|---|
| timeouts (#3) | **X-043** (`plan/EXPERIMENTS.md:170`): "amended the schedule from the measured rate and left the timeout in the same file untouched" — exactly `4295cef`. Also `doc/negation-restart.md:709` (P17 Phase 0k: "never from ms/step"). **X-043's guard is still CODE NONE**; the guard that would have caught this was specified and never built. |
| a rate taken from another card (#3) | memory `fleet-gpu-rates` (the ws-rtx4090 rate was "ASSUMED"); the GPU KB's transfer warning |
| OOM, first launch (#1, #4) | CLAUDE.md S16 pre-flight: *run a short REAL run before a long one*; where a module has a synthetic and a real source, one test must cross the seam |
| skipped step, missing flags, rc ignored (#6, #7) | CLAUDE.md: *a guard that SKIPS is indistinguishable from one that succeeded* (`EvalHarness._draw`); WR-71; WR-105 (failed commands recorded nowhere) |
| unread result (#8) | GAP-RUNS-016: `ptr_frac_gold = 0.0` for 263,800 steps that nobody read; a 21,287-minute gap already in `ORCHESTRATOR.log` |
| uncommitted producer (#10) | WR-98 |
| provenance sha (#11) | WR-123, WR-78 |
| register split (#11) | WR-108…113 renumbering; WR-111 |

**The pattern is the one CLAUDE.md names for S16:** each defect was a default nobody checked against
a contract — a timeout against a measured rate, a batch against a full-shape run, a scorer call
against its validity inputs, an exit code against a reader.

---

## 8 · What went right

- **The pre-registration held, and it is why this post-mortem can be short on doubt.**
  - Signed before launch and re-signed before relaunch, with the population sha committed ≈4 h before
    launch.
  - The 2.4-day fallback was not re-read when one run projected 2.67 d.
  - The RV-07 2×2 failure was recorded rather than reinterpreted.
  - No threshold moved.
  - Because the decision rule was fixed, a negative result reads as a negative result.
- **The pairing discipline worked.** Every (epoch, seed) group was drawn on one card (validated 60/60
  across the 4090s). Across all 18 verdict files there are 0 verdict conflicts, and the unverified
  fraction is 2e-6.
- **The verifier controls are clean.**
  - Gold is accepted on 997/1,000 in every arm. The same three rendering defects fail every time, and
    they cancel in paired gains.
  - Every near miss is rejected (3,870 / 3,648 / 3,647).
- **No run crashed.** The guarded resume fired correctly, with ≈1 min dark.
- **Held-out loss was measured with identical corruptions across checkpoints**, so its curve is
  comparable within a run.
- **The follow-ups were fast and self-auditing.** X-064 ran an adversarial check on its own report
  (152/169 figures reproduced, 7 refuted, errata committed). X-062 landed inert first, and `v5e-score`
  was byte-identical on the live campaign (`fc5231b`).

---

## 9 · Corrections to existing records

| record | says | should say |
|---|---|---|
| `[S43f]` `score/SUMMARY.json`, `score-headline/` | D7 UNREAD (population_sha, r9.*) | D7 `none`, no arm qualifying; validity met on rescore (`postmortem/score-rescored/`) |
| `doc/s43f-report-2026-10-10.md` §1.0 | "Seeds 1 and 2 differ in the initial weights and in the training data order" | They differ in data order and sampling noise only. Initial weights are identical (`init_seed = 0`, `scmd/model/scmd.py:243, 803`). |
| same, §1.0 / X-062 doc §2 | 169,408 training rows | the view's `n_examples` is **161,461** (config, amendment A5); 169,408 is the training *split* the core lists were counted on. Both documents should say which. |
| same, whole | "as of Sat 16:20Z", no headline | the headline (§2.1 here) |
| `score-headline/SUMMARY.json` | epoch-16 pass@32 for 3 runs (`none` s1 0.0166) | superseded by `score/` (0.0188); score-headline was scored before the interim groups finished |
| orchestrator message, 12 Oct; `score_l1seq160.py`'s `card_rule` | 5080 vs 4090 sequential draws "agree on only 35/64" | no measurement artifact for 35/64 was found. The committed figure is **64/128** for X-064's 512-step sequential sampler (`exp/seq-early-exit:doc/seq-early-exit.md:59`). Both say the same thing — about half the draws differ across card types — and `l1seq160` keeps every per-target difference within one card, so neither number moves a result. |
| `plan/EXPERIMENTS.md` | X-063 = "[S43f] evaluation" | commit `0285070` also uses X-063 for the syntax-aware decoder. One of them needs a new id. |

---

## 9b · What moved after this report (2026-10-13)

- **Action 1 is DONE.** The maintainer approved it manually, 03:15Z, and the orchestrator carried
  it out.
  - `/data/scmd/data/s43f_v1/score/` now holds the rescore (`postmortem/score-rescored/`,
    byte-identical by `cmp`), so D7 reads "qualifying arms []" with every validity row passing.
  - The original is kept as `score.unread-orig-2026-10-11/`, with provenance in
    `score.REPLACED-2026-10-13.txt`. `score-headline/` is untouched.
- **R9 and per-arm qualification rows are now emitted** by `v5e-score` (`090e94f` on
  `v5e/core-shown`). `--population`/`--r9` are not yet REQUIRED flags: the rest of action 1's code
  half is still owed.
- **CF-18: a caveat on every resumed [S43f] run.**
  - Fact: `MdlmObjective`'s private mask generator was never checkpointed, so a resumed flat run
    re-drew its masks from the seed. The orchestrator's code-tree smoke measured it: step-6 loss
    3.113 resumed against 3.049 uninterrupted.
  - Resumed runs: none s2 and top100 s1 (third, at step 2,523); top100 s2 and lean_core s2 (after
    the queue timeouts); top100 s1 again at step 234,639.
  - Reading — reasoning, not a measurement: a replayed mask stream paired with new examples is
    still an independent draw of the same distribution, and both core arms trail at BOTH seeds,
    including seed 1, where the comparator never resumed. So it is not expected to move D7.
  - The fix is `bd0f6dd`. [S43h] makes its presence a validity condition.
- **[S43h] is signed for arms 1–2 and arm 1 is training.**
  - `config/gates.toml` on `v5e/core-shown` (`ae7ffc8`) carries the block:
    `lean_core_shown` and `init_shown`, the named core SHOWN like every other constant
    (`doc/v5e-d7-arms-2026-10-13.md`), against these `none` runs, reused.
  - It replaces X-062.
  - `lean_core_shown` has trained on third since 03:05Z; `init_shown` follows on top.
  - Arm 3 (`none_deep`, a rebuilt view) awaits its view freeze and its own signature.

## 9c · The maintainer's rulings on §10, 2026-10-13 evening

| # | ruling | status |
|---|---|---|
| 6 | **Yes for v5e, not for v6.** `l1seq` (sequential + early exit) is the default sampler for every **v5e** campaign pre-registered from now on, pinned in its stanza before any draw. **v6 campaigns do not inherit it.** `[S43h]` keeps its signed headline sampler and reads `l1seq` beside it. | recorded here; the orchestrator is told |
| 1 (code half) | approved | **done**: `pm/v5e-postmortem-actions` @ `0763a70` (off `v5e/s43h-arm3`; unit tier 4,992 passed, 0 failed). `v5e-score` refuses without `--population` and `--r9`. `--unofficial` allows a development read, but only into an explicit `--out` that is not `<campaign>/score`. |
| 2 | approved | **done**: `doc/s43f-report-2026-10-10.md` carries a Corrections section (the headline, the seeds, the two row counts) |
| 4 | approved | **built, awaiting merge.** X-043, queue schema 2: every job declares `expected_minutes` and its source, and the effective `timeout_s` must be ≥ 2× it (`pm/x043-queue-duration` @ `ce84319`, code `5e112fa`). The draw pre-flight runs one full-shape batch at the pinned batch size on the target card before `draws.jsonl` exists, and turns an OOM into a refusal (`pm/v5e-postmortem-actions` @ `0763a70`). Built against today's queues, the 2× rule would refuse every live training queue. [S43h] arm 3's 5-day timeout against a 3.9–4.2-day estimate (≈1.2×) is exactly X-043's case. Tree-train's `--deadline` budgets cannot be expressed as a duration; that is the maintainer's question, recorded in the X-043 row. |
| 5 | **check** | **checked, and the claim holds.** Details below. No code change: the ruling asked for a check, not a fix. |

**Action 5 in detail.** Measured with `tools/measure/v5e_postmortem/init_identity.py`, comparing each
run's earliest checkpoint with fresh builds at `init_seed` 0 and 1 (numel-weighted cosine over the
90 shared matrices).

| runs | step | cos(s1, s2) | cos(run, init 0) | cos(run, init 1) |
|---|---|---|---|---|
| `s43f-none` s1/s2 | 2,523 (epoch 1) | 0.922 | 0.900 | −0.00005 |
| `s43h-leancore-shown` s1/s2 | 40,368 (epoch 16) | 0.182 | 0.226 | 0.0003 |

- Every v5e run starts from the `init_seed = 0` draw, the running `[S43h]` arms included.
- `[S43h]`'s stanza does not claim otherwise, and its pairing is within-seed, so it is unaffected as
  signed. Its two-seed CI, like `[S43f]`'s, carries no initialisation variance.
- Outputs: `/data/scmd/data/s43f_v1/postmortem/init_identity_{none,leancore_shown}.json`.

**`[S43h]`'s R9 is recorded before its score.**
- No v5e launcher logs R9, and `v5e-score` now requires the file. So R9 at construction was
  re-derived on CPU now, before any `[S43h]` draw is scored. Tool:
  `tools/measure/v5e_postmortem/r9_at_construction.py`.
- All four arms are **in band**: `none`, `lean_core_shown`, `init_shown`, `none_deep`.
  - Arms 1–2 launched at `2653fc8`. The `scmd/model` diff from there is additive: the
    `pilot_v5e_deep` tier only.
  - Arm 3 launched at `9237d80`, with an empty diff.
  - `none`'s calibration is byte-identical to the `[S43f]` re-derivation.
- Files: `/data/scmd/data/s43h_v1/r9/r9_at_construction{,.provenance}.json`. Pass the first to
  `v5e-score --stage S43h --r9`.

§11's "the rescore is not the record until action 1 is taken" is superseded: action 1 was taken on
13 Oct (§9b).

## 10 · Proposed actions, cheapest first

Each is a proposal for the maintainer. None is taken by this document.

| # | action | cost | settles |
|---|---|---|---|
| 1 | **Rescore `[S43f]` into `score/`** with `--population tests/fixtures/eval_populations_v5e.json --r9 postmortem/r9_at_construction.json` (keeping the current `score/` as `score.unread-2026-10-11/`), and make `orch-s43f-verify-v2.sh` pass both flags. **Make `--population` and `--r9` required for `v5e-score --stage S43f`**, and emit the three `eval.s43f_r9_in_band.*` rows from the file. | 2 CPU-min + a small code change | D7's committed state; defects #7, §2.4 rows 1 and 3 |
| 2 | **Correct the [S43f] report** (§9 rows 2–4) and carry §2.1's headline into it | an hour | the record |
| 3 | **Run H-A and H-B's teacher-forced tests** on existing epoch-100 checkpoints, CPU or one idle card for minutes | ≈1 h | whether X-062's larger static core is predicted to lose more; worth having before [S43g] is signed |
| 4 | **Build X-043's guard**: a queue's `timeout_s` refused unless derived from a measured rate on that card class. Also a draw-launch pre-flight that runs one full-shape batch at the pinned batch size on the target card. | a day | defects #1, #3; the third recurrence |
| 5 | **Feed the run seed into `init_seed`** for future multi-seed campaigns, or state in the stanza that seeds vary data order only | a line + a pre-registration note | §2.3 |
| 6 | **Read `l1seq160` at 1,000 targets** (draws due Tue). The 200-target read is in §4b: the ranking holds and the sequential sampler lifts every arm. If the 1,000 agree, **adopt `l1seq` as the default v5e sampler** for X-062 and later campaigns, pinned in the next stanza before any draw. It is report-only here: the signed rule fixes `[S43f]`'s sampler and cannot be re-read. | already running | §3.2's reading at scale; the sampler for [S43g] |
| 7 | **A reference arm before any further v5e scale-up**: a `deps_removed` draw (the source must first accept the ablation) and/or `matched_ar()` at pilot size | 1–2 pilot runs | C1 on v5e at all |

## 11 · What is not claimed

- **No hypothesis in §4 is tested.** H-A and H-B are explanations consistent with the anatomy, each
  with a named test.
- **The R9 values are re-derived**, not a launch record. The re-derivation is deterministic and
  reproduces RV-03's prose, but it is not what the launch measured.
- **The rescore is not the record** until action 1 is taken.
- **No cross-pilot number is compared** (§5).
- **The rejection classes are a regex reading of Lean's messages**, kept in `anatomy.json`. The 10
  classes the X-064 check could not rebuild are not re-derived here.
- **The CI is evaluation noise only** (§2.3).

## Provenance

| artifact | sha256 (prefix) | produced by |
|---|---|---|
| `/data/scmd/data/s43f_v1/score/SUMMARY.json` | `20f0da4b` | `v5e-score`, 11 Oct 15:28Z |
| `postmortem/anatomy.json` | `aff3451a` | `tools/measure/v5e_postmortem/anatomy.py` (+ `gold_info.py`) |
| `postmortem/decision_robustness.json` | `ddba36b1` | `tools/measure/v5e_postmortem/decision_robustness.py` |
| `postmortem/r9_at_construction.json` | `bbcebfe2` | `tools/measure/v5e_postmortem/r9_at_construction.py` |
| `/data/scmd/data/x064/passk_variants.json` → `l1seq160` | `c0db9a1c` | `x064_draws/l1seq160/score_l1seq160.py` via `finalize.sh`, 12 Oct 17:03Z (§4b) |
| `postmortem/score-rescored/` | — | `v5e-score` with `--population` and `--r9`, rc 0 |

The scripts run from `~/LeanDLLM-v5e-train` (`4e68c2c`, branch `corpus/v5e-train`) with
`PYTHONPATH=.`: they import the v5e code, which this branch does not carry. They are copied here so
the figures have a committed producer (§6 defect #10). Host: node1, CPUs 16–31, no GPU.
