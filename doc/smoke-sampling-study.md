# The S16 smoke run's sampling problems — an in-depth study

**Written 2026-08-07.** Scope: everything that made the 20-epoch pilot smoke's *sampling* numbers
wrong, misleading, or unreadable — split into the two families the evidence actually separates:
**harness/sampler defects** (the measurement was wrong about the model) and **dataset/corpus
defects** (the measurement was right, and it was measuring a corpus property nobody had written
down). The R8 grad-norm story (GAP-RUNS-007) is out of scope — it is a training-stability
measurement question, not a sampling one.

Authority note: every number here is quoted from `reports/S16-runs-runs.{md,json}`,
`reports/gaps/S16.json`, `reports/gaps/S17.json`, or the commit that measured it, and is marked
with its origin. This document decides nothing and moves no threshold; where a decision is owed,
it names the owner and the pre-registration constraint.

## Corrections (2026-08-07, same day — the adversarial audit)

An adversarial re-audit (three independent exploration agents, a 12-agent refutation workflow,
and a measured verification matrix over the bit-exact `$data` copy) corrected this study before
its first commit. Each correction is applied in place below AND summarised here, because a reader
of the original sections deserves to know what moved:

1. **§III.3's mechanism (1) is REFUTED and its row is rewritten.** The claim "`resolve_deps`
   consults `NameUniverse.theorems`" is false — the extraction splits on `universe.is_premise`
   (a module-prefix test) alone, and the committed `deps_v3` carries `Set` as a dep 1,028 times.
   The non-theorem share is flat across strata (26.9/30.5/29.8%): a slice of the name
   distribution, not a mechanism. The prescribed pre-R4 "rule alignment" is withdrawn: it is a
   no-op on eval verdicts (stage 2 re-derives the same set inclusion at `verify.py:482`), at
   stage 2 it would widen ambient `A` by 88,421 constants, it repairs 19.0% of rows rather than
   27.6%, and it breaks R1's floor — 9,032 gold rows have an entirely-non-theorem DEP SET, and
   the adversarial pass measured the flip directly: 7,123 `deps_removed_floor` rows go
   inadmissible→admissible, the floor falling 0.9076 → 0.8551 (the two figures are different
   quantities: the dep-set population vs the proof-citation verdicts that actually move).
2. **The dominant mechanism is GAP-RUNS-009, the INSTANCE JOIN-MISS** — `iter_blocks` selects on
   the elaborator's `is_thm` while `deps_v3` covers source-keyword `parsed_pairs`, so 14,025
   blocks (14,024 `instance`) have no deps record, are emitted with `BASE = ∅`, and account for
   76.5% of GAP-RUNS-008's rows, 80.2% of its citations, 7 of its 9 eval-draw findings, and
   13,926 shard rows. It also closes the 25.8%↔31.50% waterfall exactly (47,205 + 14,025 =
   61,230; − 484 build drops = 60,746) — the two figures §III.2 treated as one population are
   two populations. Honest missing-gold rate over the extracted population: **1.67%**.
   `n_no_deps = 60746` had been in the builder's own `SUMMARY.json` since S8b, reported nowhere.
3. **§I.5's GAP-RUNS-002 consequence was overstated** (and the ledger's too): a non-covering
   index could NOT have put a gold dependency in a slot — `add`/`_redistribute` skip banned
   names and `draw` re-checks and raises; three independent defences. The reachable effect was a
   slot shortfall and an inflated supply figure. The guard also shipped in the same commit as
   the view, so no committed state ever lacked it.
4. **§I.1's mechanism sentence was wrong**: `Decl.to_json` emits `value_sep` unconditionally;
   the real cause is that S2's committed `records.jsonl` PREDATES the field. Consequence worth
   keeping: after any re-extraction the recovery path will silently stop firing.
5. **A fourth GAP-RUNS-008 mechanism exists**: bare-root over-resolution — stage-1 false
   positives where a bare token resolves to a premise the proof never cites (`sq`, where
   `local_binders`' docstring names the miss; `Classical.arbitrary`; `Finset.add`). The three
   named mechanisms cover ~30% of citation mass; this class heads the unclassified 70%.
6. **The sampler fixes are correct against their stated invariants, and the invariant is
   one-sided** — with the adversarial pass then correcting two of the audit's own readings.
   (a) The residual drawn-`<pad>` leak at content-argmax positions is real on both arms and
   MEASURED on the pilot checkpoint at T = 0.7: ~0.6–2.0 commits per candidate, each a silently
   render-deleted token — but it is DELETION-shaped, not the ranking cascade (that stays closed
   post-fix; the reopened channel is context-absorption → deferral → fallback pad). (b) The
   terminal-vs-deferring pad-rule asymmetry between the arms is structural and undisclosed, but
   the "57.3% ⇒ majority regime ⇒ biases R4 toward SCMD" reading is REFUTED: 57.3% is the
   all-masked zero-context diffusion statistic, the AR arm's informed-visit proxy is ~3.6%, and
   every measured proxy (17/34 unrecovered truncations, deferral recovering 42% to content but
   only 3–4% to gold, the G1 deletions) leans the OPPOSITE way — the bias direction is UNDECIDED
   until an AR checkpoint exists and both arms run identical targets. (c) The repair loop is
   never wired on the CLI path and its own sampler is T = 0 — but the S17 headline is
   pre-registered repair-free (`repair_rounds_headline = 0`), so the silent loss is the C3
   repair-yield diagnostic, which has no producer, not the headline. (d) The draw path is
   unseeded and CPU-bound (`torch.multinomial` ~1.7–2.0 s/call at the probe shape, dominating
   the 404 MB/step transfer ~50×): ~80× S16's candidate volume at the FULL campaign, i.e.
   ~60–70 h of CPU multinomial with the GPU idle.
7. **The committed pass@1 is no longer re-derivable from disk**: the on-disk `pass1.json` reads
   83/800 = 0.10375 against the report's 86/800 = 0.1075, because an unseeded probe re-run
   overwrote the emit-time artifact at a fixed path (Δ = 3 verified ≈ 0.35 sd of an unseeded
   re-draw — benign noise, not report-integrity; the seeded target draw reproduces the identical
   63/137 stratum split in both). Its strata are themselves evidence: zero-gold 0.2778 vs
   has-gold 0.0237 — the stratum with nothing to select outscores C1's regime 11.7×.
8. **Two new shard-level measurements from the verification matrix**, recorded here because no
   ledger row carries them yet [m] hyperlolipop over the bit-exact `$data` copy, 2026-08-07:
   (a) **4,620 rows carry gold slots but ZERO pointer labels**, and 19,748 of 429,538 gold slots
   (4.60%) are pointed at by no `V+j` label — a population `_strata` counts as `has_gold` although
   the pointer head has nothing to learn from it, sitting directly under `ptr_frac_gold` and the
   `[S17]` stratification; 13,801 slots (3.21%, over 11,308 rows) sit at the `Lp` truncation cap.
   (b) The 9 duplicate-name rows are train-side in ALL THREE splits (no straddle today), but the
   side is decided by the FIRST record's file while the twins live in DIFFERENT files, and 3 of
   the 8 names occur in dep sets — so the hazard is latent and flips live on any re-split or
   rebuild, invisibly to `assert_no_leakage`, which compares name sets.

---

## 0. The headline, and why it was wrong twice

The committed sequence for `run.pass1_nonzero` over `[S16]`'s 200 `file`-test targets, n = 4,
T = 0.7:

| reading | value | what it actually measured |
|---|---|---|
| first committed probe (`3538c83`) | **0/800**, 0 render errors | the `value_sep: None` harness defect, plus the sampler's pad cascade |
| gold control, first run (`5dc4cdc`) | **0/42** | the harness defect alone, isolated |
| after the `None`-key fix | **354/400 = 0.885** | the residual `value_sep` default defect (3.35% of corpus) plus the corpus |
| after the separator recovery (`3d1835d`) | **366/400 = 0.915** | the corpus itself — 13 of 17 residual failures are corpus, not harness |
| re-taken probe (final, in the report) | **86/800 = 0.1075** | the model, under a 0.915 harness ceiling |

Two consecutive readings of the same zero were confidently wrong before the third was right:

1. *"The pipeline works end to end and a 20-epoch model simply cannot prove yet"* — drawn from
   0/800 with zero render errors. Falsified by the gold control: gold proofs, byte-identical to
   source that S15's oracle verifies at 1.000000, also scored 0/42 through the same path. The zero
   was the harness.
2. The train-side control's 0/800 was read the same way and was wrong the same way — both
   controls sat behind the same defective field.

The instrument that broke the loop was **a control whose only correct answer is known**
(`--gold-control`, `f48d1dc`): three facts that could not all be true (gold verifies at 1.0
elsewhere; greedy emits gold token-for-token on 21/200 targets; the probe reads 0) and one
measurement that says which is false. Everything in this study descends from taking that control
seriously.

---

## Part I — Harness defects: the measurement was wrong about the model

### I.1 `value_sep: None` — a present key defeats every default under it (`5dc4cdc`)

`lean_verifier` destructures its context with `.get(key, default)`:
`value_sep=ctx.get("value_sep", " := ")`. `contexts_for` built that context as
`{k: r.get(k) for k in keys}` — and `records.jsonl` does not carry `value_sep` for most
declarations, because S2's committed records PREDATE the field (it landed at S3). *(Corrected
2026-08-07: an earlier edition said `Decl.to_json` emits it conditionally — it emits it
unconditionally, so any re-extracted records will carry the field and the recovery below will
silently stop firing.)* So the
comprehension wrote `value_sep: None` on nearly every target, and a key **present with value
`None`** sails past `.get(key, default)`. Every `Target` was assembled with no separator at all,
and every candidate — gold included — failed elaboration.

- Impact: the committed 0/800, the train control's 0/800, and the readings drawn from both.
- Fix: absent keys are now **omitted** so the consumer's defaults apply
  (`scmd/eval/smoke.py:171-174`); the regression test asserts the *consumer's* contract (no value
  may be `None`; the default must be reachable) rather than a key list.
- The general shape, which had already bitten 24 hours earlier in `EvalHarness._draw` (see II.2):
  **a defensive default that cannot fire is indistinguishable from one that succeeded.** A `None`
  a `.get` default cannot see is worse than a missing key, because it looks like data.

### I.2 The ` := ` default is silently wrong for 3.35% of the corpus (`3d1835d`)

One layer down: with the key genuinely absent, `Target`'s ` := ` default applied — and for 134 of
4,000 sampled declarations [m] the declaration's `stmt_source` already carries the separator and
the head of a term proof (` ` 112, `\n  ` 22, three singletons; the legitimate defaults are
` := ` 2,276 and ` :=\n  ` 1,587). Appending ` := ` there produces `… id fun _ => := trivial` and
Lean answers `unexpected token ':='`. One of the five affected control targets rendered
byte-identical to mathlib's own proof and still failed — the tell that the defect was in assembly,
not in text.

- Fix: the separator is **recovered, not guessed** — `stmt_source + value_sep + proof_source` *is*
  the declaration text, so the slice between them with `char_end` fixing its width recovers it
  exactly (the same recovery `canon_one` has used since S3). Only when the key is absent; a
  zero-or-negative width falls back to the default rather than `""`, because no evidence about the
  separator is not evidence of an empty one.
- Moved the gold control 354/400 → 366/400 and emptied the whole `unexpected token ':='` class.
- Why S15 never met this: `gold_oracle.jsonl` carries the field explicitly, which is why the
  oracle reads 1.000000 over the same population.

### I.3 Latent path and name-resolution defects on the same probe path

Small, but each sat on the exact path the smoke's emit runs through, and each is a class:

- **`contexts_for` joined an absolute path onto a root** (`6038cfb`): `records.jsonl`'s
  decl-level `file` is absolute while `prepare_targets` does `Path(mathlib_root) / r["file"]` —
  which silently discards the root. Worked on the host it was written on; wrong tree on any other.
- **`cmd_r4_declare` raised `NameError` unattended at 01:52** (`9e9b1ef`): the one function in its
  module that didn't import `MetricStore` locally was the one no test called. R4's
  pre-registration silently did not happen; the chain correctly carried on to arm 2, which is also
  why nothing surfaced it. The durable fix is the bytecode-level check
  (`test_cli_names_resolve.py`: any `LOAD_GLOBAL` absent from module globals and builtins is a
  latent `NameError` — decidable without running anything), which immediately found a second one
  in shipped code (`cmd_bm25`).
- **`scmd/report/cli.py` read `RunRow.config_resolved`, a field that does not exist** (`6038cfb`)
  — any `s16-gate --ar-run` with both runs registered raised `AttributeError`. The repair reports
  its own coverage: `matched_from_runs` diffs the 11 of 18 `MATCHED_FIELDS` the run records
  actually store *and returns the fields it could not reach*, because "0 fields differ" over an
  unnamed subset is a claim about a comparison nobody made.

The common shape, named in `9e9b1ef`: **paths that run once, late, on another host, with hours of
GPU either side** are where this project's defects concentrate, and the smoke's job was to flush
them at grep cost instead of pair cost.

### I.4 The dtype seam: the real corpus hands `int32` and only the loss notices (`33f73e4`)

`scmd.data.dataset.collate` stores ids as `int32` (right for a 192,836 × 64 × 80 array);
`F.cross_entropy` has no integer kernel below 64 bits; embedding lookups accept `int32`, so the
forward pass **runs** and only the loss dies. The entire M5 suite was green because every test
used `SyntheticSource`, which builds `int64` torch tensors directly — the real seam
(`torch_collate`, `ShardSource`'s only caller) had zero coverage. Found at step 12 of a
7.6-hour run's pre-flight.

- Fix: promotion in `torch_collate` — the seam where numpy's storage choice becomes torch's
  compute choice — plus a test that reaches a finite loss through `MdlmObjective` from a *real*
  collated batch.
- Rule extracted: where a module has a synthetic source and a real one, at least one test must
  cross the seam with the real one. And: **run a short real run before a long one.**

### I.5 The 2.5× throughput defect the pre-flight caught (GAP-RUNS-002, closed)

Not a sampling defect, but it gated whether the smoke's sampling numbers would exist at all:
`distractors._take` walked the whole 100,853-name premise universe per example to remove a mean of
3.6 banned names — 42.68 ms per micro-batch against a 16.87 ms budget, projecting 45.23 epochs/day
against a 54.03 floor. The smoke would have landed RED on a *correct* threshold after 22.8 h.
Profiling (not the prefetcher GAP-M5-011 prescribed) put 85% in that one line; `_EligibleView`
(O(|banned|), consumed identically by `random.sample` — 60 parametrised exactness cases) took it
to 2.63 ms, 16.2×, *below* the gap's own "is a prefetcher worth building" line. A second defect
fell out of testing the first: a non-covering index was trusted, which reported banned names as
eligible. *(Corrected 2026-08-07: the ledger's "could put a gold dependency in a slot" is
overstated — `add` and `_redistribute` skip banned names and `draw` re-checks the assembled list
and RAISES, so the reachable consequence was a loud slot shortfall and an inflated GAP-M2-012
supply figure, not a silent label corruption. The guard also shipped in the same commit as the
view, so no committed state ever lacked it.)* `_take` now requires `len(index) == len(pool)`.

---

## Part II — Sampler defects: the samples themselves were wrong

### II.1 GAP-M3-004 — R10 keyed the `<pad>` exclusion off the draw, not the argmax

The central sampler defect, and the best-documented cascade in the project.

**The rule vs the code.** `scmd/model/sample.py`'s module docstring states R10: *"a masked
position whose ARGMAX is `<pad>` does not compete in the ranking"* — exclusion from **ranking**,
not from **resolution**, which is what makes the pad-eating cascade impossible while keeping
termination. The implementation read `pad_pred = masked & (pred == cfg.pad_id)` where `pred` is
the **sampled draw**. At `temperature = 0` the two tensors are identical — and that is the only
regime the suite exercised (`SamplerConfig` defaults to 0.0; `[S10]`'s overfit gate runs there).
§9 draws every candidate at **0.7**, because `EvalProtocol.__post_init__` refuses `n > 1` at
temperature 0. So the divergent regime was exactly the one the eval runs in and no test did.

**The mechanism, measured on the pilot checkpoint [m] node1 (`99a76a4`).** Over 18,116 masked tail
positions the argmax is `<pad>` at **1.0000**, p50 P(pad) 0.9994 — the model has solved
termination. At T = 0.7 a tail position becomes rankable exactly on the ~1.5e-3 of draws where the
tempered mass escapes `<pad>` — and because every *non*-leaking tail position is held at `-inf`,
**the leaks are the only rankable positions left and win the slots**. ~12,000 draws → 18.2
expected leaks (predicted 18.2–22.9 from one forward pass; observed 20.9), each permanent because
the process is absorbing, each dragging ~15 further tokens the model then genuinely wants given
the corrupted context. Result: 326.3 predicted tokens against a gold 10.6 — **31× over**, 314.84
junk tokens per example, **96.6% of emitted tokens not gold content**. `references/notes/
kim2025rainbowpadding.md` predicted this in writing on 2026-08-03 and asked for this measurement.

**The trichotomy** (real checkpoint, T = 0.7, identical targets [m]):

| variant | predicted length | note |
|---|---|---|
| shipped (keyed on draw) | 326.3 (31× gold) | `against_argmax` 167.2 |
| `exclude_pad_from_ranking = False` | 7.2 (0.68×) | **truncates** — the mirror failure; R10 is load-bearing because the argmax is `<pad>` at 57.3% of *content* positions too |
| keyed on the argmax (the fix) | 19.2 (1.8×) | `against_argmax` exactly 0 |

Both naive options are mirror-image failures — precisely what the rainbow-padding note predicted,
with neither variant then measured. Both now are.

**Effect on quality [m]:** exactly-correct proofs at T = 0.7 restored to 0.078 — identical to
greedy, recovering 100% of the temperature-induced loss — up from 0.047; precision
0.0337 → 0.2428 (7.2×), F1 0.062 → 0.241; output *shorter* than greedy (71.7 vs 168.2);
diversity preserved (32/32 distinct outputs, only the tail goes deterministic).

**The disclosed cost:** content accuracy falls 0.1569 → 0.1249, because keying on the argmax also
excludes the 57.3% of content positions whose argmax is *wrongly* `<pad>`. That traces to the
training signal (II.4), is a separate P4 decision (rainbow padding or loss reweighting), and is
explicitly *not* a reason to keep a sampler that discards 96.6% of every candidate.

**Blast radius:** `s16-pass1` builds the sampler at 0.0 and `EvalHarness._draw` overwrites to 0.7,
so S16's 0/800 went through this path; `[S17]` draws n = 64 at 0.7, so **R4's headline would
have**. S9's invariance and S11's resume never call the sampler (verified); S10's gate runs at
T = 0 and is bitwise identical.

### II.2 The AR arm was broken differently — twice — and both ran in R4's favor-or-against ledger

The matched-pair discipline (nothing may differ between arms except the model) was violated by two
independent sampler asymmetries:

1. **The protocol's temperature never reached `ArSampler`** (`bcd8ae9`, pre-flight).
   `EvalHarness._draw` set temperature only on a sampler exposing `.cfg` — via a
   `getattr(obj, "attr", None)` guard whose skip is indistinguishable from success. `ArSampler`
   keeps `self.temperature`, default 0.0. So §9's matched AR arm drew *n* **identical greedy
   proofs and reported them as n samples** — the exact degenerate case
   `EvalProtocol.__post_init__` refuses at configuration, arriving through the one door that check
   does not cover, on the arm R4 compares against. Fix: a sampler the protocol cannot reach is
   **refused** at `scmd/eval/harness.py:671` rather than silently drawn from.
2. **The AR arm had no counterpart to R10** (`c1e4f9f`). `ArSampler` is built `eos_id=None` over a
   corpus in which `EOS_ID` occurs **zero** times, so `done` never fires and it samples all 384
   positions; above T = 0 each position leaks pad-boundary violations the same way. It was **32×
   less exposed** than the diffusion arm (373 draws vs ~12,000 — a left-to-right pass gives each
   position one draw where 32 denoising steps give it 32) — but *less exposed is not symmetric*,
   and the asymmetry ran in R4's headline **against the arm that has to win**.
   `ArSampler.honour_pad_argmax` (default True, `sample.py:367-409`) now commits `<pad>` wherever
   the model's own argmax is `<pad>` — the same invariant as `exclude_pad_from_ranking`,
   `against_argmax == 0` on both arms, bitwise inert at T = 0 (so S10/S11 fixtures unmoved). With
   the rule off the stub still leaks (0.04 junk tokens/draw at P(pad) = 0.987385 [m]), so it is a
   rule something needs, not a precaution.

The rule extracted into `plan/TO-PLAN.md` §2: any sampling-protocol change (including the
never-swept temperature — see Part IV) must land on **both arms or neither**, before the campaign,
never mid-campaign.

### II.3 The estimator built to read the decoder — and the three ways its first derivation was wrong

`tools/measure/gold_path.py` (`00ba916`, `fb9ca6c`, `104d9a7`) computes **P(gold | T) exactly**
from one gold-forced rollout, exploiting the sampler's own structure: `pad_pred` keys on the
argmax and `_topk_mask` ends `& isfinite`, so the *eligible* set per step is a function of the
state alone — no dependence on temperature or draw. Where it fits the quota, the gold-consistent
trajectory is unique and `log P(G;T) = Σ log_softmax(L_i/T)[gold_i]` is exact; pass@k at every k
follows analytically from `1 − (1−p)^k` without drawing.

Three subtleties, each wrong in the first derivation and each a general lesson for anyone
modelling this sampler:

- `sample.py` commits the **argmax**, not the draw, on a row with nothing rankable left — the
  factor there is an **indicator**, not `softmax(L/T)[gold]`. Applying the tempered factor
  manufactures a temperature dependence the code does not have.
- The unrankable fallback restores finiteness to the whole masked row — it is the *normal* tail
  path, not an edge case.
- Exactness is **two** conditions: `determined` (forced take set) *plus* `gold_invariant` (every
  masked position's argmax is gold, so every ordering commits gold). Both are counted per step,
  never assumed.

And the discipline that makes it trustworthy: `_quota` and `_topk_mask` are **called, not
reimplemented** (argsort's tie-break is unspecified; fp32 `conf` saturates at 1.0 — a second
implementation would be biased in a way no test catches), and `--validate` cross-tabulates the
estimator against the shipped sampler at T = 0 with zero off-diagonal cells over the campaign's
200 targets. That validation is also what armed the gold control: 21 targets provably emit gold
token-for-token under greedy, so a probe reading 0 was contradicted by arithmetic, not by hope.

### II.4 The fact under both sampler failures: the training signal is 98.77% "this is PAD"

`tools/measure/demask_probe.py` (`f8adafa`), built to quantify the eyeball report *"answers
largely correct but drowned in approximated elaboration, and the model cannot find the end of
sequence"*, measured over corpus_v2 [m]:

- proof block 64 × 384 = 24,576 positions: **98.63% PAD, 0 occurrences of `EOS_ID` anywhere**;
- of 11,505 masked/scored positions, gold is PAD at **98.77%**;
- median gold proof: **11 tokens in a 384-position block**;
- among non-pad gold, pointer rate **8.51%**.

**There is no end-of-sequence token to find** — a gold proof is `[content…, PAD, PAD, …]` and
`proof_mask` is the only record of where it stopped. So the model solving termination
(P(pad) ≈ 0.9994 on the tail) is the objective working as trained; the leaks were a sampler
defect *interacting* with an extreme class imbalance the dataset chose. This also reframes R9:
`ptr_frac_gold ≈ 0.62%` is a rate over positions that are 98.8% pad; among content positions it is
8.51%, 82× higher — so `run.ptr_frac_pred` (0.771× of gold, PASS) is a ratio of two pad-dominated
marginals and weaker evidence than it looks. `plan/P8-gate/caveats.md` §17 records the follow-on:
R9 needs a pointer precision/recall, landed with the S17 runs or not at all.

Downstream decisions parked on this fact (P4's, not the sampler's): rainbow padding
(`kim2025rainbowpadding`) or a loss reweighting for the 57.3%-wrong-pad-argmax on content
positions; and the `<pad>` FLOP waste (56.9% of encoder positions; `enc_proj` 71.3% of forward
FLOPs) that makes packing the GPU KB's largest unclaimed win at 1.866×.

### II.5 Probe hygiene: making the diagnostic unable to impersonate the measurement

Three deliberate design moves worth keeping as patterns:

- **`--plumbing` is a stamped mode, not a smaller `--targets`** (`94a01e9`): the probe reads its
  shape from `[S16.thresholds]` so `n` cannot be widened until the answer stops being zero;
  plumbing output emits `run.pass1_nonzero_PLUMBING_not_the_gate` and leaves the required key
  absent, so the stage stays INCOMPLETE. The refusal lives in the row builder — where a file
  becomes a row.
- **The payload says *why* it was zero** (`e759847`, `fdbc11c`): verdict-status histogram plus
  render-error/inadmissible/correct-but-inadmissible counts (a zero of render errors is a harness
  reading; a zero of elaboration failures is a model reading), and — after the gold control's
  `{error: 2, inadmissible: 24, incorrect: 20}` proved a count cannot name its rows — a
  per-failure `failures` list with decl, draw, status, `outside_base` content and first error,
  capped at 64 rows beside exact counts so truncation can never read as a total.
- **The train-side control was pre-registered** (`3538c83`): the same probe over targets the model
  saw ~20 times, report-only because a control that can fail the stage stops being a control.
  Non-zero-train beside zero-test is a generalisation reading; zero-both is a capability reading —
  opposite remedies, decided by data instead of argument.

---

## Part III — Dataset defects: the measurement was right, and it was measuring the corpus

### III.1 GAP-RUNS-004 — the loop held nothing out (fixed at `f7f6a87`)

`splits.py` defined all three splits since S6, `cmd_build` wrote `splits.json` beside the shard —
and the shard is ONE (`manifest.json`: `"split": "all"`), `ShardSource.from_host` built a dataset
over all 192,836 rows, and `grep -n split scmd/train/run.py` returned two hits, neither a split.
The 20-epoch smoke trained on the test side of `file`, `temporal` and `novel_premises` alike.
Harmless for `[S16]`'s pipeline bit (the probe's source string names the contamination); fatal for
`[S17]` conditions 1 and 3, because a model trained on its own eval set is exactly what R1 exists
to detect. S6/S8b's "zero leakage" was between splits — a different, still-true property.

The fix's four load-bearing choices, each protecting an invariant that would otherwise silently
break:

1. **The three-way intersection, not one split**: `[S17]` scores one checkpoint on all three, so
   trainable = train-side in all three → 168,807 rows, **12.4608% held out** [m], not ~5%.
2. **An index mask, not per-split shards**: `split` is not an input to `_corpus_id`, so per-split
   shards would carry the *same* `corpus_id` over different bytes — and `corpus_id` is what
   `ckpt.require_same_config` compares on resume.
3. **`IndexStream` shuffles the universe so `sampler_index_sha256` fingerprints *which* rows**:
   previously the permutation depended only on `(run_seed, epoch, n_examples)`, so two different
   equal-sized subsets digested identically and a cross-subset resume would have been accepted.
4. **`example_id` stays the shard row**: mapping positions→rows in `__call__` would make it
   split-dependent and silently re-roll every example's distractors.

And the pin moved in the same commit — `[S16].epochs_per_day` 63.57 → 72.62, `[S18]` 22.13 → 25.28
— because a smaller epoch raises epochs/day with no model getting faster; `[S16]`'s was re-pinned
*while it still passed*, which is the strongest available answer to "would the re-pin have
happened if the row had passed?". S16's committed report deliberately keeps 63.57: its arms ran on
all rows and measured 62.07, which against the new band would pass by 0.55% — a pass for the wrong
reason.

### III.2 GAP-RUNS-006 — 31.50% of the corpus has nothing to select

**60,746 of 192,836 rows carry ZERO gold slots** [m] — every one of their K slots is a distractor.
The rows' existence was known (S3: 25.8% zero-dependency; mechanism in `references/lean/`: a
`simp` proof naming zero premises consumes 16 constants — R7). *(Corrected 2026-08-07: 25.8% and
31.50% are DIFFERENT populations, and the gap between them is GAP-RUNS-009 — 13,926 of these rows
are `instance` targets the dependency extraction was never asked about, not R7 at all; 46,820 are
S3's genuine zero-dep class. See the Corrections section.)* What was never written down is the
consequence for the gate:

> C1 is "with `BASE` given and sufficient, proving becomes **selection** and arrangement over a
> finite presented set" — and on a third of the corpus there is nothing to select.

Consequences, each measured:

- Directly explains `ptr_frac_gold ≈ 0.6%` (the pointer head has no correct answer on a third of
  rows).
- These rows are **unsolvable-by-construction** under §3's admissibility conjunct: their gold
  proofs cite real premises anyway (not "provable from ambient `A`"), so `BASE` cannot admit the
  human proof.
- The gold control confirms the stratification: zero-gold rows **53/63 = 0.8413** vs has-gold
  **130/137 = 0.9489** — a 10.8-point gap, 10 of the 17 failing targets zero-gold.
- The probe's draw (63/200 = 0.3150) matches the corpus rate exactly, so `[S17]`'s full eval
  inherits the same third.
- "Sufficiency 1.0" (S6/S8b) is true *as defined* and vacuous here: an empty resolved dep set is
  vacuously sufficient.

**Deliberately not repaired.** Filtering changes `corpus_id` and voids every figure measured
against corpus_v2 — and is not obviously right, since a prover must learn some goals need no
premise. The decision taken 2026-08-05 with the number visible: **stratified reporting** —
`[S17].pass1_stratify_by_gold_count`, pre-registered *before either R4 arm ran* (`440adf1`), a
disaggregation, not a gate: same 1,000 theorems, strata recombine into the headline exactly.

### III.3 GAP-RUNS-008 — 6.60% of gold proofs cite outside their own `BASE`, in three mechanisms

The gold control's residual (13 of 17 failures `admissible = False`, 3 with Lean happy) was first
a count; `tools/measure/missing_gold.py` made it a record, and the corpus scan settled
corpus-vs-draw: **12,997 of 196,929 parsed blocks (6.5998%)** have a gold proof citing a premise
their own `BASE` does not contain [m] (49.4 s CPU, beside the live pilot). The eval draw's 9/200 =
4.50% is 1.1 sd below expectation at that rate — a sample of it, not a seed artifact. The figure
is a **lower bound**: it calls `verify.admissibility` stage 1, which defers what it cannot justify.

Stratified, the two strata say opposite things: zero-gold rows **17.18%** vs has-gold rows
**1.83%** (9.4×; 81% of the defect in the zero-gold stratum). On rows that do present their
premises, extraction is **98.2% sufficient** — the number C1's own regime actually runs at.

Three separable mechanisms were claimed over 28,002 citations of 13,855 distinct names (54.7% of
affected rows missing exactly one) — *corrected 2026-08-07: the citation figures were computed on
`missing[:16]`-truncated lists (untruncated: 28,367 / 13,986), row 1 below is refuted, row 0 is
the real dominant mechanism, and a fourth (bare-root over-resolution: `sq` 27 where
`local_binders` misses a local, `Classical.arbitrary` 32, `Finset.add` 26) heads the ~70% of
citation mass rows 1–3 never covered*:

| # | mechanism | share / head names | owner | cost | before R4? |
|---|---|---|---|---|---|
| 1 | ~~Extractor and verifier disagree on the premise filter~~ **REFUTED 2026-08-07**: `resolve_deps` never consults `NameUniverse.theorems` (the split is `universe.is_premise`, a module-prefix test; `Set` is a dep 1,028× in committed deps_v3). The 27.6% non-theorem share is FLAT across strata (26.9/30.5/29.8%) — a slice of the name distribution, no causal role. The "rule alignment" is withdrawn: no-op at stage 1 (stage 2 re-derives), +88,421 ambient constants at stage 2, repairs 19% not 27.6%, breaks R1's floor (9,032 gold rows become offenders) | 27.6% of citations — but present in every stratum equally | (no owner — not a mechanism) | — | **NO** |
| 0 | **THE INSTANCE JOIN-MISS (GAP-RUNS-009)** — `iter_blocks` selects on elaborator `is_thm`, deps extraction covers source-keyword `parsed_pairs`, so 14,025 blocks (14,024 `instance`) have no deps record and ship with `BASE = ∅` | **76.5% of missing-gold rows, 80.2% of citations, 7 of 9 eval-draw findings** | corpus build seam (`scmd/tok/corpus.py` vs `scmd/lean/corpus.py`) | pre-register the stratum decision before S17 reads its numbers; corpus repair (either predicate) changes `corpus_id`, post-R4 | stratum decision **YES**; corpus change **NO** |
| 2 | **Category axioms consumed via `simp`** — R7 measured end to end | `Category.assoc` 310, `comp_id` 224, `id_comp` 162, `smul_assoc` 122 | corpus (S3 re-extraction from `usedConstants`) | changes `corpus_id`, voids every corpus_v2 figure | **NO** — explicitly forbidden before R4 |
| 3 | **Tactic-head atoms** (`symm` 71, `trans` 50) — a known deferral not reaching every position | small | verify.py lexer-position rule | small | optional |

Misattributing the join-miss stratum as R7 was the error the decomposition needed to prevent and
did not — row (1) was itself a misattribution, a flat property dressed as a mechanism. Record:
`tests/fixtures/missing_gold.json`
(both scans, top-50 names with theorem/vocabulary flags, the nine eval-draw targets by name with
the premises they were denied). Filed on **S17's ledger** because S17 must act on it and S16's
ledger is frozen by its committed report.

### III.4 GAP-RUNS-005 — the harness ceiling itself: 0.915, characterised to the last target

The gold control's final residual, 17 distinct targets over 200, by mechanism:

- **10** cite a name outside `BASE` + **3** more do so with Lean happy (`correct_but_inadmissible`)
  — the corpus classes above (8 of 12 examined have no `deps_v3` record at all and 0 gold slots —
  *2026-08-07: that observation was GAP-RUNS-009 showing through, one generalisation short*;
  3 cite names S3 genuinely missed, e.g. `CategoryTheory.Category.assoc` — R7 end to end).
- **2** are a case-alternative label expanded to its full name (`| basic u hu =>` →
  `| TopologicalSpace.GenerateOpen.basic u hu =>`, `Invalid alternative name`) — **GAP-M4-001's
  first named defect, still live after `03442e7`**; the `term_spans` infotree-offsets pass
  subsumes this whole class.
- **2** are elaboration (`Fields missing: mpr`, `Unknown constant MvPolynomial.R`).

The render half, measured separately (`tools/measure/gold_render_check.py`, CPU ~90 s): only
**99/200 gold blocks render back to mathlib source exactly**, 0 raise, and **85 of the 101
differences are pure name qualification** (`simp [tensorHom]` → the fully-resolved name) — by
design, since the eval decodes pointers to real names to verify in real Lean, and *mostly*
harmless. "Mostly" is the operative caveat: a resolved full name does not always parse back inside
its own namespace (S15's second mechanism), so the qualification family stays on the watch list
until `term_spans` lands.

The ceiling is **disclosed beside the figure, never divided out** — a corrected rate would be an
estimate presented as a measurement. It applies to both R4 arms identically, so it does not bias
the comparison; it compresses it, and a 2-point R4 result would have to survive being asked about
it.

---

## Part IV — The open surface before S17 reads pass@1 as a result

Everything below is measured; what remains is decision or small, owned work. Order follows
`plan/TO-PLAN.md`.

1. ~~Mechanism (1) of GAP-RUNS-008 — align stage-1 admissibility's premise filter with S3's~~
   **WITHDRAWN 2026-08-07** (refuted; see Corrections). Its replacement on the pre-S17 surface is
   GAP-RUNS-009's stratum decision: pre-register how the 14,025 instance join-miss rows are read
   (sub-stratum of `pass1_stratify_by_gold_count`, or excluded from the R4 read) BEFORE the
   pair's numbers are seen. Nothing cheap lifts the pass@1 ceiling; disclosure and stratification
   carry it. **BOTH DECIDED 2026-08-07.** The R4 read is **disclosure only** — the sub-stratum
   `pass1_stratify_by_no_deps_record` landed in `c2e7f0e` and no exclusion is pre-registered, so
   the headline stays over the population both arms trained on. The CORPUS repair is
   **option (d)** — widen the extraction (`--population elaborator` → `deps_v4` → corpus_v3), not
   narrow the corpus — decided against (c) on the measured degeneracy of the population (27.24%
   `where`-bodies, 60.24% `inst*` names, only 2.59% cited as a dep elsewhere: dropping them costs
   7.22% of a data-constrained corpus and buys almost nothing back). Phase 0 has landed and is
   behaviour-inert; the Lean pass waits for the AR arm. `plan/P8-gate/caveats.md` §20 carries the
   sequencing and the pre-registered pre-flight rule.
2. **Per-target verified counts in the pass@1 payload** — pass@2/3/4 are currently unrecoverable
   from a completed probe even though the draws were taken. One line; must land before the FULL
   campaign or it publishes one point of a curve it paid to compute (TO-PLAN §1).
3. **Temperature 0.7 has never been swept** — it is a pre-registered protocol constant; a sweep
   must be declared as its own report-only measurement *before* the number it would change is
   read (WR-20), and run on **both arms** or it unmatches the pair. The GAP-M3-004 lesson is the
   warning label: the pad leak was invisible at T = 0 and 31× at 0.7 — temperature interacts with
   sampler rules nonlinearly here.
4. **The zero-gold third** — decision already taken (stratified reporting, pre-registered); what
   remains is reading `[S17]`'s headline through it: the C1 claim is tested by the has-gold
   stratum, and the zero-gold stratum's ceiling is structural (0.8413 even on gold proofs).
5. **The pad-dominated objective** — P4's open decision (rainbow padding vs loss reweighting vs
   packing), parked with three measured inputs: 98.77% pad share of the training signal, 57.3%
   wrong-pad-argmax on content positions, 56.9% pad share of encoder positions with `enc_proj` at
   71.3% of forward FLOPs.
6. **GAP-M4-001's `term_spans` pass** — subsumes the case-label class and the name-qualification
   family in the harness ceiling; the one real design choice (re-run S3 emitting offsets vs a new
   pass) has been on the record since 2026-08-01.

---

## Part V — The failure patterns, stated once

Eight shapes recur across Parts I–III; each earned at least one structural check.

1. **A defensive default that cannot fire is indistinguishable from one that succeeded.**
   `value_sep: None` past `.get(k, default)`; `getattr(sampler, "cfg", None)` skipping
   `ArSampler`. Both now refuse instead of defaulting. (Tests assert the consumer's contract, not
   the producer's key list.)
2. **Regime blindness**: the suite exercised T = 0 only; the eval runs at 0.7; the defect lives
   exclusively above 0. Any rule with a temperature-dependent branch needs a test in the regime
   the protocol actually uses.
3. **Matched-pair asymmetry**: a rule landing on one arm alone (R10, temperature plumbing) runs
   *in R4's headline* with a sign nobody chose. The pad-invariant test now asserts against both
   samplers in one test.
4. **A zero is not a reading until a control says which zero.** Gold control (known answer 1.0),
   train control (generalisation vs capability), plumbing mode (stamped, cannot satisfy the gate).
5. **A count is not a record.** 200-target draws cannot attribute corpus-vs-draw
   (`missing_gold.py --all` can); a status histogram cannot name its rows (`failures` can); a
   step row cannot read a rare-class rate (`series_pack` can).
6. **Definitions go vacuous at the boundary.** "Sufficiency 1.0" over an empty dep set;
   "zero leakage between splits" while the loop reads no split; "0 fields differ" over an unnamed
   subset. Each repair states its own coverage.
7. **Synthetic test doubles hide the real seam.** `SyntheticSource`'s int64 vs the shard's int32;
   the stub-vs-natural-checkpoint rule in the sampler's own docstring is the same principle run
   the other way (a natural checkpoint may not exhibit the failure; a real corpus may).
8. **The unattended path is the exposed path.** NameErrors at 01:52 between GPU arms; the
   silent-CPU `resolve_device` fallback (TO-PLAN §5, recorded, deliberately not fixed
   mid-flight). The static `LOAD_GLOBAL` check is the class-level answer for the first; a
   `require_cuda`-style precondition before the fallback is the named shape for the second.

The one-sentence version of the whole study: **the smoke's sampling numbers were wrong for five
separable reasons — two harness, one sampler, two corpus — every one of which was invisible at the
regime the tests ran in, and every one of which was separated from the others by building a
control with a known answer before arguing about the reading.** That method — control first,
decompose by mechanism, disclose ceilings instead of dividing them out, pre-register the decision
before the number it changes is read — is what turned 0/800 into 86/800 *with the model
unchanged*, and it is the template S17's full campaign inherits.
