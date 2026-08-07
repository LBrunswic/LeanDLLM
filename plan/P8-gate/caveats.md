# P8 — caveats · do / don't

This is the phase where the project's honesty controls either work or do not. Every caveat here is
about **not letting a result reshape the criterion that judges it**.

---

### 1. R1 is evaluated first, and it is not one of four parallel checks

If deps-removed pass@1 is not ≤ 0.20× headline **and** ≤ 5 pp absolute, the model is reciting
mathlib. In that state the SCMD-vs-AR comparison **is not a valid measurement of anything**, and
running it produces a number that will be quoted.

R1's action is *"stop; fix splits; re-run"*. There is no branch where you report the comparison with
a caveat attached.

---

### 2. Pair the comparison — an unpaired test discards real wins

Paired McNemar on **the same 1,000 theorems**. Pairing is free. An unpaired 3σ rule would demand
~6 pp and throw away a genuine 3 pp win.

---

### 3. The BASE-shuffled arm's *informative* half is the AR one

SCMD's shuffle-invariance is a near-tautology — §5.1's invariance is structural and S9 already
measured it at < 1e-12. Running it only on SCMD produces a meaningless 99.5% and looks like
diligence.

`chen2024premiseorder`: **over 30%** lost to premise permutation alone on models that read premises
as a prompt, amplified as distractors are added. That asymmetry sits **inside** a comparison the
project defends as matched, so the comparison must report it — not a later reader.

> **Do** run every ablation on both arms and report them as pairs.
> **Don't** run an ablation only where you expect it to pass.

---

### 4. The name arm inverted, and the gate key must be renamed with it

Randomised names are the **default** under v1.2, so v1.1's `opaque_names` arm is the baseline and
the informative arm is **real names**. Expected ≈ no change; a large move in either direction is
name-surface sensitivity.

Rename `opaque_rel_drop_max` in the same commit that lands the inversion. A gate key whose name
describes the opposite arm is how a later reader draws the wrong conclusion from a passing row.

---

### 5. Report the AR arm's best-epoch checkpoint

`muennighoff2023scaling` puts AR saturation near **4 epochs**. A matched 100-epoch schedule may be
well past the AR arm's best. The checkpoint is free.

> **Don't** win against a handicapped baseline without saying so. C2 predicts the AR arm saturates —
> that is the *claim*, and it is only evidence if the AR arm was allowed its best shot.

---

### 6. A PASS here is a pass against the weaker of two available tests

§9's baseline is **fixed-order** AR. `du2026a3` argues an any-order arm would make the gate
genuinely decisive; `xue2025anyorder` argues the AR/MDM comparison is architecturally confounded
unless the arms are matched exactly (which `ScmdConfig.causal` is designed to ensure).

The `do_not_proceed_if` clause says this in `gates.toml`. The **report must say it too** rather than
let a green badge overstate it. `pannatier2024sigmagpt` is the optional any-order AR arm if the
budget appears.

---

### 7. `inconclusive` is a verdict, not a failure to decide

It is first-class in the `comparison` table and must be renderable in `compare.html`'s verdict box.
A UI offering only pass/fail will quietly convert one into the other.

---

### 8. Pre-registration only counts if it is committed before the runs finish

Three `comparison` rows with `declared_at` set at S16. This is the same device as `gates.toml`, and
the property WR-11 established: **it cannot be repaired afterwards.** A rule written once the curves
are visible is not a rule.

---

### 9. Two deferred decisions land here, and both can escalate

- **BM25 `k1`/`b` against verified pass@1.** If the smoke's pass@1 is too weak to separate the grid,
  the decision escalates to S17's full campaign **and the report says so**. Do not pick under noise.
- **The `retrieval-hard` false-negative rate**, sampled **per `k1`** — the head of the ranking is
  where both true deps and usable-but-uncited siblings concentrate. **Sample it; do not filter on
  it.** Filtering makes the tier easier in the one direction §7.1 already fears.

---

### 10. R8 and R9 are cheap to catch at S16 and expensive at S17

R8 fires on a sustained grad norm > 5× the post-warm-up baseline; R9 fires when pointer emission
collapses to ~0 or ~100%. Both are visible in the 20-epoch smoke. **Fix them before spending
1.403 days** — **measured**, not derived: the SCMD arm completed 100 epochs on 2026-08-07 at
33.67 h [m] node1. (21.5 h was `Lp = 32`, 2.38 days was `Lp = 80` unoptimised, 1.57 days the adopted
stack, 1.377 the [d] from `epochs_per_day = 72.62` — see §11 below.) That is what the S16 gate
exists for.

---

### 11. The throughput pins here were measured at `Lp = 32` — **DISCHARGED at P4, 2026-08-03; re-pinned again 2026-08-04**

111.8 epochs/day and the VRAM cap both predated S6's `Lp` move, and this entry ordered the re-pin.
It landed as a `DEVIATION` block in `[S16.thresholds]`, old and new values both visible, and the
same for `[S18]`: **42.0 epochs/day** and **24.141 GB** for the pilot, **16.2** and **14.863** for
main. Kept as a record rather than deleted, because the pin that was predicted to be stale is the
evidence that the re-pin was not chosen after seeing which way it fell — it fell 2.7× the wrong way.

**Then it moved a second time, in the other direction.** On 2026-08-04 `[perf].compile_model` and
`[perf].flex_cross_attention` were defaulted ON (1.516× pilot, 1.370× main, measured through the pass
`[S9]` pins from), so both derived keys were re-derived arithmetically in the same commit:
**63.57 epochs/day** and **22.318 GB** for the pilot, **22.13** and **13.870** for main. Left alone
these rows would have gone RED *because the model got faster* — 63.57 against a band of [35.7, 48.3]
is +51.4% — which is the concrete reason `[S9].impl_default_off_until_measured` requires the flip and
the re-derivation to be one commit.

**And the number this entry called "the one still not measured" now exists — the row is tightened.**
The pin was the micro-**32** measurement while `configs/pilot40m.toml` runs micro-**16**
(GAP-M5-006), and this entry recorded why carrying the old 12.9 would have been worse than stale:
micro-16 *projected* to 11.45 GB, so 12.595 with the +10% rule, *below* 12.9 — the smoke would have
passed a bound describing a different `Lp`, a different micro-batch and a different card occupancy.
GAP-M5-006's two `gpu24` tests then ran and **passed** in session `2026-08-04T141247Z-node1`, the
session that emitted the committed S9 report, and micro-16 measured **10.485 GB / 115.806 ms** — the
projection was **1.20× high**. `peak_vram_gb_max` is therefore **11.533** (10.485 + 10%), which
discharges the instruction this entry and `[S16]`'s block both carried in writing before the number
existed. WORK_REVIEW WR-66.

**Two things that follow and are recorded rather than implied.** GAP-M5-006's own decision rule was
*"if it exceeds ~180 ms the halving is not free"* — measured 115.806 ms, so the halving **is** free at
a cost of 2.6% per example (138.16 vs 141.89 ex/s), which is ~1 epoch/day. And `epochs_per_day` is
**not** moved with the VRAM row: 63.57 is `[d]` from the micro-32 step time, the shipped micro-16
split measures 61.90, and 61.90 is inside ±15%. Nothing pre-registered moving that key, so it is
disclosed in `[S16]`'s block instead — the tightening above was ordered in advance and this one was
not, and that difference is the whole reason one moved and the other did not.

**Still owed, and it needs node1:** `reports/gaps/S12.json`'s GAP-M5-006 still reads
`state = "open-not-yet-under-test"` with a `fix` that calls the two tests "written … and unrun". The
ledger is coupled to the committed S12 report by
`test_the_committed_report_carries_the_gap_ledger_it_was_emitted_from`, so editing it requires
re-emitting S12, whose `gpu24` tier only node1 can run.

---

## Do / don't, condensed

| do | don't |
|---|---|
| Evaluate R1 before the comparison | Report a comparison from a model that recites |
| Pair on the same 1,000 theorems | Use an unpaired 3σ rule |
| Run every ablation on both arms, report as pairs | Run an ablation only where it will pass |
| Report the AR arm's best-epoch checkpoint | Compare against a saturated baseline silently |
| State the fixed-order-AR caveat in the report | Let a green badge carry the claim |
| Commit the rule with `declared_at` before the curves exist | Write the rule after |
| Escalate a decision the data cannot make, and say so | Pick under noise |
| Re-pin throughput against the frozen `Lp` | Carry a `Lp = 32` figure into a `Lp = 128` run |

---

### 12. "Matched" at `wd = 0.1` measures regularisation, not paradigm — and the verdict inverts

**This is the most serious caveat on this page.** `xu2026dataconstrained` runs exactly this
comparison at 257M: *"With wd = 0.1, we reproduce the finding that dLLM (3.60) outperforms
multi-epoch AR (3.88). Large weight decay dramatically improves both: it reduces AR loss to 3.42
and, when ported to dLLM, reduces dLLM loss to 3.48."*

**The winner changes on the single hyperparameter §8.1 holds equal across both arms.** At the
default, diffusion wins; tuned, AR wins. `gao2025whatmakes` (wd 0.1 "fails to prevent overfitting")
and `kim2026infinitecompute` (optimal wd 0.8–3.2, optimal epochs 8–16) reach the same place
independently. Running both arms for 100 epochs at wd 0.1 trains the AR arm far past its own
optimum — a handicap dressed as a control.

Two things compound it. `torch.optim.AdamW` applies `η·λ·s_t`, so "wd 0.1" is not even constant
*within* a run — it decays with the cosine (`wang2025adamwwd`, `lingle2024mutransfer`, which
measures this breaking LR transfer). And `yang2022mutransfer` Table 1: **regularisation
hyperparameters are not μTransferable**, so a value tuned on pilot-40M cannot be carried to
main-150M.

**Rule.** Each arm gets its **own** tuned weight decay and its **own** epoch count, selected on
validation and **pre-registered before the gate runs**. §9 already requires the AR arm's best-epoch
checkpoint beside its epoch-100 one (`muennighoff2023scaling`); this extends the same logic from
epochs to regularisation. Equal hyperparameters are not a matched comparison — they are an
unmatched one that looks tidy.

---

### 13. The gate states a threshold and no statistical power

`n_theorems_min = 1,000` and `n_samples = 64` are set; no power calculation is attached to either.

`miller2024errorbars`: detecting a **5-point** pass@1 gap at 80% power needs ~500–1,000 verified
targets. `pass1_gap_pp_min` is **2.0 pp** — a *smaller* effect than that — so 1,000 theorems is
likely underpowered for the threshold the gate actually asserts. And `card2020power`: McNemar's
power lives entirely in the **discordant** cell, so two arms deliberately sharing corpus, tokenizer
and premise encoder minimise the very quantity the test consumes. **The project's matching
discipline and its statistical power pull against each other**, and nothing currently records that.

**Rule.** Compute and pre-register the MDE at `n_theorems_min` × `n_samples` **before S16**, and
raise `n` or `K` until MDE ≤ `pass1_gap_pp_min`. Resampling is the cheap axis — `miller2024errorbars`
measures K=1→10 cutting MDE 13.2% → 7.5%, and K proofs reuse one REPL environment, so this is
compute the project already has. An underpowered **pass** is not the safe direction: Type-M error
means a barely-significant result systematically *overstates* the effect it reports, and R4's pass
is what authorises a 2.4-day run.

Add `wang2026blockwise` (4M–134M, from scratch, 8 seeds, "frequent optimization failures") and the
gate needs **≥3 seeds per arm** before a single-seed difference means anything.

---

### 14. One checkpoint samples a curve that changes sign

`ni2025superdata` finds AR ahead early and diffusion late, with the crossover arriving **later for
smaller models** and later on generative benchmarks than on multiple-choice. At 47M, SCMD sits ~21×
below anything measured there.

**Rule.** Report pass@1 for both arms at several epoch checkpoints, not only at 100. `inconclusive`
is already a first-class verdict in `[S16]`; a comparison read at one point of a curve known to
invert is precisely what it exists for.

**The counterweight, which points the other way:** `ni2025quokka`'s data-constrained fit — whose
grid *contains* SCMD's point — puts the optimum near **62M parameters and ~297 epochs** for ~31.6M
unique tokens, making 100 epochs ~3× too *few*, with the authors' own caveat that the fit
"tend[s] to overshoot epochs and underestimate model size". So the epoch budget is not clearly
wrong; it is unexamined, and the gate currently assumes it.

---

### 15. NELBO is not a proxy for pass@1, in either direction

`zhao2026stilltransfer`: two variants sat within **2–3% of baseline loss while dropping 6–16
downstream points**. `lourie2025unreliable`: predictable scaling in only **39% of 46 tasks**.
`feng2025theoreticalmdm`: sequence-level correctness needs denoising steps **linear** in sequence
length, and SCMD runs 32–64 at `Ly = 384`.

**Rule.** Never substitute a loss comparison for the gate, including inside S16's smoke. This is
already the project's position on `C_crit` (a validation-loss crossover against a pass@1 gate); the
above turns that from an argument into a measurement.

Related, and it lands on C3 rather than R4: `olausson2026twotemperatures` finds confidence-ordered
unmasking **maximises pass@1 while flattening pass@k**. SCMD's sampler is therefore tuned *for* the
gate's metric and *against* the repair rounds C3 rests on. `repair_rounds_headline = 0` already
separates the two measurements; this says the sampler choice is not neutral between them either.

---

### 16. The AR arm's best-epoch checkpoint will be DELETED before anyone looks for it

`configs/base.toml` sets `ckpt.retain = 16` and `Runner.checkpoint` calls
`ckpt_mod.prune(self.paths.ckpt, keep_last=self.spec.ckpt_retain)` (`scmd/train/run.py:922`) with
**no `keep_steps`**. At one checkpoint per epoch that keeps epochs 85–100 of a 100-epoch run.

§5 above requires the AR arm's best-epoch checkpoint beside its epoch-100 one, and
`muennighoff2023scaling` puts AR saturation near **epoch 4** — which `prune` would delete around
epoch 20, eighty epochs before the report needs it. `ckpt.prune` already takes `keep_steps` for
exactly this, and says so in its own docstring: *"Pinned steps exist because §9's comparison wants
the epoch-100 checkpoint AND `muennighoff2023scaling`'s best-epoch one for the AR arm, and the best
epoch is not known until after it has been passed."* The parameter was written for this requirement
and nothing has ever passed it.

**Rule.** Pin the early epochs before the S17 AR arm starts. Epochs 1–16 are ~15 GB against 48 TB
free, so retaining them outright is cheaper than deciding which one matters. Recovering a pruned
best-epoch checkpoint costs a ~1.4-day re-run of the arm.

**DONE, 2026-08-05.** `ckpt.pin_first` exempts the earliest *n* checkpoints from `prune`; `base.toml`
declares it `0`, `pilot40m.toml` and `main150m.toml` set **16**, and `ar40m.toml` inherits the pilot's.
The pinned set is read off disk by POSITION rather than named by step, because `ckpt.every_steps = 0`
resolves the cadence against a realised epoch count and there is no step number to write down before
the run — and reading a prefix is well-defined *precisely because* the prefix is exempt, so it never
moves. Asserted over 100 simulated epochs with the window passing it repeatedly, not just at the end.

---

### 17. `run.ptr_frac_pred` is a MARGINAL RATE, and R9 needs an accuracy

Measured over S16's first arm: the ratio rises 0.596 → 0.774 across 17 epochs and plateaus, with
`ptr_frac_gold` stable at 0.0062. R9 is clear and converging from below — the model began
under-using the pointer head and learned to use it more.

But the row counts how often the model emits *a* pointer, never whether it emits the *right* one. A
model pointing at random slots at roughly the correct frequency reads identically to one pointing
correctly slightly too rarely, and the difference between those is the whole of **C1** — "proving
becomes selection and arrangement over a finite presented set". `ptr_frac_pred` cannot separate them
and was never able to.

**Rule.** Add pointer precision/recall at S17 — at positions where gold is a pointer, does the argmax
choose the same SLOT. The tensors are already gathered in `MdlmObjective.terms`
(`_pointer_counts(flat, gold, vocab_size)`), so it is a counting change and not a second forward
pass. It must NOT be added mid-campaign: it changes the training step, and an arm that has it cannot
be compared with one that does not.

**And read it off `series_pack`, never off a step row.** `ptr_frac_gold` is ~0.6%, so one step
carries about six gold pointer tokens among ~38,000 scored positions. A single row read during S16's
first arm gave 0.51× and looked like R9 drifting toward its 0.2 floor; the ~82-step bucket the gate
actually reads said 0.774. The same applies to any rate over a rare class.

---

### 18. Run a SHORT REAL run before a long one, and profile before building a prescribed fix

S16's pre-flight cost an afternoon and caught five defects, three of which would have surfaced only
after GPU-days: a 2.5×-over-budget batch assembly, an `int32`/`int64` mismatch that killed a run at
step 1, and a hold-out that did not exist. Two specifics worth carrying:

- **`--steps 12` before `--steps 60280`.** The dtype failure was invisible to the entire M5 suite
  because every test uses `SyntheticSource`; twelve real steps found it in ninety seconds.
- **Profile before implementing the fix a gap names.** GAP-M5-011 prescribed a prefetcher; profiling
  put 85% of the cost in one line of `distractors._take`, and removing it made the prefetcher
  unnecessary by that gap's own threshold. The gap's instruction was "measure first" and the
  measurement changed the answer.

---

### 19. GAP-RUNS-004 is CLOSED — the split landed as an index mask, and the pin moved with it

**Done, 2026-08-05, before S17's pair.** The loop held nothing out: `splits.py` had defined all three
splits since S6 and `cmd_build` had written `splits.json` beside the shard, but `corpus_v2`'s
manifest reads `split = "all"` and `ShardSource.from_host` built a dataset over every row — so the
20-epoch smoke trained on the test side of all three. Harmless for `[S16]`'s pipeline check and fatal
for `[S17]` conditions 1 and 3, because a model trained on its own eval set is exactly the case R1
exists to detect.

**Four things about the shape, each of which the obvious implementation gets wrong.**

- **It is the three-way INTERSECTION, not a union of hold-outs.** `[S17]` scores ONE checkpoint on
  `file`, `temporal` and `novel_premises`, so a row is trainable only if it is train-side in all
  three. Measured on node1: `file` 183,019 · `temporal` 187,197 · `novel_premises` 183,195 →
  **intersection 168,807, i.e. 12.4608% held out**, not the ~5% any single split suggests.
- **An index mask, not per-split shards.** `split` is not an input to `_corpus_id`
  (`scmd/common/ids.py`), so per-split shards would carry the SAME `corpus_id` over different bytes
  — and `corpus_id` is what `ckpt.require_same_config` compares on resume. The mask leaves
  `corpus_id`, `GOLDEN_INDICES`, `batch_golden.npz` and every S8b figure untouched.
- **`IndexStream` shuffles the UNIVERSE, so the digest fingerprints which rows.** Previously the
  permutation was a function of `(run_seed, epoch, n_examples)` alone, so two different subsets of
  equal size produced the same `sampler_index_sha256` — and a run that crashed on the full shard
  and resumed against a hold-out of coincidentally equal size would have been accepted. With
  `universe=None` the index is `list(range(n))` bitwise, so S11's resume fixtures are unchanged.
- **`example_id` stays the SHARD ROW.** The subset is applied once, where the permutation is built,
  never in `__call__` — mapping positions to rows there would make `example_id` depend on the split
  and silently re-roll every example's distractors.

**And the pin had to move in the same commit, because the epoch got smaller.**
`[S16].epochs_per_day` 63.57 → **72.62** and `[S18]`'s 22.13 → **25.28**, both `[d]` from the same
un-edited ms/step over 168,807 rather than 192,836. No model got faster. `[S16]`'s row was re-pinned
**while it still passed** — 72.62 sat inside the old band by 0.67% — which is the strongest available
answer to `[S9]`'s own test, *"would the re-pin have happened if the row had PASSED?"*. `[S18]`'s
would have gone red left alone (+4.0% past a 10% ceiling), and its calendar goes 4.52 → 3.96 days.

**S16's committed report keeps 63.57 and must not be re-emitted against 72.62.** `verify` re-derives
from the gate block EMBEDDED in the report, so the artifact stays valid; but S16's three arms ran on
all 192,836 rows and measured 62.07, and 62.07 against 72.62 ± 15% passes by 0.55% — a pass for the
wrong reason, which `[S16]`'s own block calls "strictly worse than one that is loose and says so".
The ledger entry therefore moves when S17 emits, in the same commit, which is the propagation
`test_the_committed_report_carries_the_gap_ledger_it_was_emitted_from` enforces.

### 20. The 2026-08-07 adversarial audit: resolutions, owners, sequencing

**Context.** An adversarial verification campaign (three exploration agents, a 12-agent refutation
workflow, a measured matrix over the bit-exact `$data` copy) re-derived every S16 finding, refuted
one (GAP-RUNS-008 mechanism (1)), found the join-miss underneath the zero-gold stratum
(GAP-RUNS-009), and left a set of residual defects, each now carried by a gap entry and an
`xfail(strict)` test. This section is the resolution plan — what is done, what waits, and on what.

**Done, 2026-08-07, behavior-inert (safe with the pair mid-flight).** `[S17.thresholds]` gains the
pre-registered sub-stratum (`pass1_stratify_by_no_deps_record`), the three payload-integrity
contracts (`per_target_counts`, `records_seed`, `append_once`) and the two disclosure rows
(`sampler_pad_commit_both_directions_report_only`, `pass1_r10_reachability_report_only`) — all
report-only or instrument contracts, no threshold moved. The false annotations at the defect sites
are corrected (`iter_blocks`' docstring no longer claims `parsed_pairs`; `build.py`'s drop
inventory; `smoke.py`'s `value_sep` mechanism; `sample.py`'s post-loop reachability comment). Six
gap entries land on S17's ledger beside GAP-RUNS-008/-009, each with a test.

**PRE-FULL BATCH — must land after the AR arm completes and before the FULL campaign's first
payload; one commit, eval-side only, both arms identically.** Owner: whoever opens the S17 eval.

- **GAP-M7-005 (G5).** Thread a `torch.Generator` from `spec.seed` through `EvalHarness.run` →
  `sampler.sample`, constructed on the MODEL's device (this also routes `torch.multinomial` off
  the CPU: measured ~1.7–2.0 s/call at the probe shape, ~60–70 GPU-idle hours at FULL scale, the
  multinomial dominating the 404 MB/step transfer ~50×). Record the seed in the payload
  (`pass1_payload_records_seed`). The `xfail(strict)` test flips red when this lands and forces
  this ledger entry closed in the same commit.
- **GAP-M7-004 (G4).** Decide repair's status for FULL — wire it (`EvalHarness(..., repair=)`,
  with the protocol temperature applied to `repair.sampler`, and REFUSE at construction when
  `repair_rounds > 0` and repair is None — the `_draw` pattern) or pre-register FULL-without-
  repair explicitly. Note the headline is already repair-free (`repair_rounds_headline = 0`); the
  silent loss is the C3 repair-yield diagnostic, which currently has NO producer. Note also the
  latent trap: naively wiring repair replaces candidates in place and destroys the pre-repair
  pass@k.
- **F-18 / `pass1_payload_per_target_counts`.** One line: keep per-target `(n, c)`; emit
  pass@k ≤ 32 report-only. Without it the FULL campaign publishes one point of a curve it paid to
  compute.
- **Append-once (`pass1_payload_append_once`).** The writer refuses an existing payload path; a
  deliberate re-take gets a new stem. Bought by the 86-vs-83 record (the committed S16 figure is
  no longer re-derivable from disk).
- **GAP-M1-005 (G8).** `prepare_targets`' source-slice recovery gains the one-line consistency
  guard (`src[char_start:i] == stmt_source`) so a records file read against a different local
  mathlib raises instead of fabricating a separator and header on the 3.35%.
- **Disclosure counters.** Emit `sampler_pad_commit_both_directions` per arm and the
  `gold_path.py` reachability share beside pass@1 (the two ceilings: 0.915 harness, R10
  structural).

**DECIDED-BY-MEASUREMENT, after both arms exist.** GAP-M3-005 (G1) and the terminal-vs-deferring
asymmetry (G2): the drawn-pad commit is live on BOTH arms (0.56/candidate diffusion, measured;
AR unmeasurable until its checkpoint exists) and the audit's first "biases toward SCMD" reading
was REFUTED — direction is an open empirical question. The disclosure counters above are the
instrument; any RULE change to either sampler is a matched-pair protocol change and lands on both
arms or neither, never between paired runs. Rainbow padding / loss reweighting (the 98.77% pad
signal underneath all of it) stays a P4-class decision for the next corpus/training generation.

**GAP-RUNS-009 — OPTION (d) IS DECIDED (2026-08-07) AND PHASE 0 HAS LANDED.** The seam closes by
widening the EXTRACTION to `iter_blocks`' population, not by narrowing the corpus to
`parsed_pairs`: the 14,025 blocks keep their targets and gain a real `BASE`. What decided it
against (c) is measured over that population — 27.24% are `where`-clause structure bodies, 60.24%
carry elaborator-generated `inst*` names, ~15% are `inferInstance`/one-identifier proofs, and only
2.59% of the names are cited as a dep anywhere else, so dropping them would have cost 7.22% of a
data-constrained corpus (C2) while barely touching the premise universe. It is spread over 3,106
of 8,169 modules (38.02%), which makes it a corpus-scale `resolve-deps` pass.

- **Phase 0, done and behaviour-inert.** `scmd.lean.extract.TARGET_POPULATIONS` is the ONE
  definition — three spellings of this predicate is what produced the gap, so the repair is the
  WR-21 fix applied to its own cause — and `deps_one`, `resolve_deps_corpus`, `_file_rows`,
  `build_gold`, `build_gold_named` and both CLI commands select from it by name, defaulting to
  today's behaviour. Controls: `deps-summary` over `deps_v3` re-derives every S3 figure unchanged,
  unit tier green, `gates.toml` diff empty. `resolve-deps` REFUSES `--population elaborator` into
  the default deps dir.
- **Phase 1 is a GATE, not a formality, and its rule is pre-registered in the ledger before the
  measurement exists** (the `[S8b]` `lp_ladder` pattern): a seeded 200-target gold-oracle draw over
  the `elaborator` population, scored against `[S3].gold_oracle_min = 1.0` as it stands, with the
  `where`-subset reported separately because it is the risk class. **1.000 → Phase 2. Below → the
  pass is refused, `[S3]`'s own `do_not_proceed_if` has fired, and the choice returns to the
  maintainer.** The bar does not move in either branch.
- **Phase 1 RAN 2026-08-07 (laptop probe) AND THE RULE FIRED: 65/67 = 0.9701, so PHASE 2 IS
  REFUSED.** The pre-flight cost six minutes and stopped a 99-minute node1 pass plus a corpus
  rebuild, which is the whole argument for making it a gate. What it found is **not** a defect in
  the widening: 67/67 extracted with 0 missing, mean `|deps|` 1.716, p90 3, max 13, **zero over
  `K_MAX = 64`** — the widened extraction works and these blocks do have real premises. Both
  failures are one mechanism, now **GAP-M1-006**: a `where`-clause field definition head read by
  stage 1 as a term reference. Stratified: **non-`where` 34/34 = 1.0000, `where` 31/33 = 0.9394**.
  The extractor is right (`ident_atoms` sees no `TermInfo` for a field label, so `deps: []` is
  correct) and the verifier's lexer is wrong — GAP-M4-001's mechanism at a third consumer. It shows
  up now because the shape is 11.22% of this population against 0.39% of `parsed_pairs`, 29×. The
  draw is committed at `tests/fixtures/runs009_preflight_names.jsonl` so node1 re-runs this exact
  set rather than a new one.
- **Phase 2, node1, after the AR arm — BLOCKED on the GAP-M1-006 decision.** When unblocked:
  `--population elaborator --out …/deps_v4 --no-resume` over all 8,169 files (~99 min), then the
  control that makes it trustworthy: **every declaration in `deps_v3` must have an identical dep
  set in `deps_v4`** — a widened population must be purely additive, and one mismatch stops the
  pass. Then rebuild to `shards/corpus_v3` (~166 s).

**GAP-M1-006: the repair is WRITTEN, MEASURED and INERT — and what remains is one line.** The
pre-flight rule offered two branches (restrict (d) to the non-`where` subset, or fall back to (c));
the diagnosis supported a third it did not anticipate — repair `_challengeable`, which already
defers a tactic-head atom for exactly this reason. That is legitimate rather than bar-moving: it
changes the harness, not the threshold, the population or the draw.

It was priced before being taken (`tools/measure/field_head_floor.py`, 135,699 eligible rows, 56 s
CPU). **The shipped `deps_removed_floor` is 0.907582 — independently reproducing the 0.9076
GAP-RUNS-008 recorded, which is the control saying the pass replicates `admissibility` rather than
approximating it.** The rule costs **14 rows → 0.907479, Δ −0.000103**; the variant without the
`where` condition costs 371 rows (Δ −0.002734) and fixes nothing extra. The non-theorem filter that
clause refused moved 7,123 rows. **One correction to an earlier reading in this section:
`deps_removed_floor` is NOT a `gates.toml` threshold** — no such key exists. The gate emits it as
`floor_wiring` and the criterion behind it is prose in `plan/P7-eval/objective.md:133`, which the
shipped 0.9076 already fails. The flip moves a reported figure in its fourth decimal.

**It is nonetheless OFF (`verify.FIELD_HEAD_RULE = False`), and that is the matched-pair rule, not
caution.** `admissibility` decides `admissible`, so this changes what pass@1 counts, and the two
arms must be scored under ONE verifier or the comparison measures the rule as well as the model.
The SCMD arm's pass@1 was already in flight when the repair landed (`s16-pass1 --run
s17-pilot40m-scmd`), so flipping it then would have unmatched the pair in exactly the way this
section forbids for samplers — the same argument, one module along. **The flip owes three things in
its commit**: both arms re-scored under the same value, GAP-M1-006 closed, and the pre-flight
re-run — which is `s3-measure --gold` at ~172 s, since the fixture is committed and needs no
re-extraction. Sequence: flip → re-score both arms → re-run the pre-flight → decide Phase 2.

`deps_v3` and `shards/corpus_v2` are never overwritten, and **corpus_v3 is NOT adopted for R4** —
both arms trained on corpus_v2 and keep it, so nothing here touches the running pair. The identity
is now pinned by `test_the_two_consumers_agree_under_the_elaborator_population`, which goes red if
either side moves. **R7's `usedConstants` re-extraction stays post-R4 and undecided.**
GAP-M2-013 (duplicate-name twins: side decided by the first record's file; latent, all-train today)
and GAP-M4-002 (19,748 unpointed gold slots over 4,620 rows; 13,801 slots at the Lp cap) ride the
Phase 2 rebuild, each as its own commit so each is independently revertible.

**What no one may do meanwhile**, restated from the gates block: read `[S17]` pass@1 without the
strata; exclude the join-miss rows from the R4 read without its own pre-registration commit;
quote 86/800 without its provenance caveat; or change a sampler rule on one arm.
