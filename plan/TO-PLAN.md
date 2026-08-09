# TO PLAN — captured 2026-08-06, not yet planned and not yet executed

**Status: POST-IT.** These four items were raised while the S17 pilot pair was running and the
week's credit budget was spent. Nothing here is a commitment, a threshold, or a schedule — this file
exists so that the next session starts from what is already measured instead of rediscovering it.
When an item is planned properly it moves into a phase directory (`plan/P*/`) with the four support
documents, and its row here is replaced by a pointer.

**What this file may NOT do**, because `plan/plan.md`'s authority table says so: it may not state a
threshold (that is `config/gates.toml`), a stage status (`reports/SCOREBOARD.md`), or an `[m]`
figure of its own (`reports/*.json`). Every number below is quoted from one of those or is marked as
an estimate.

---

## 1. Report: architecture generations, and a convergence/sampling-accuracy section

**BOTH SECTIONS ARE WRITTEN (2026-08-07) and this row now records what remains.**
`doc/techreport/` is re-emitted at `790e2fa`, **45 → 81 pages**, restructured into four PARTS, with
**§6 "Convergence and sampling accuracy"** (the three smoke arms, the R8 peak-vs-sustained split, R9
read off `series_pack`, the 32.58 h fault, the pad geometry, the sampler trichotomy, the exact
`P(gold | T)` instrument, the 0.915 harness ceiling) and an entire **Part IV, "The architecture
roadmap"** — nine sections: the generation ladder **G1…G7** with its admissibility rules and a
per-tier FLOP accounting (§10), a literature review built around a TRANSFER MATRIX of what each
source matches SCMD on (§11), and one section per generation (§12–§18), each with a TikZ diagram of
what moves and a CARD giving the expected effect at pilot-40M / main-150M / stretch-372M with the
source that carries it there. A new marker `[p]` (projected) distinguishes a transfer from a `[d]`
derivation, and nothing marked `[p]` may satisfy a gate.

**mHC IS NOW IN THE LIBRARY and the roadmap has a generation for it.** The draft recorded its
absence rather than citing an unarchived paper; `xie2025mhc` with its origin `zhu2025hyperconnections`
and the two cheaper members of the family (`pagliardini2024denseformer`, `xiao2025muddformer`) then
landed, and **G4 — the residual topology between blocks** exists because of it. One observation the
episode is worth keeping: **every one of Tier G.1's 47 architecture entries varies something INSIDE a
block**, so the topology between blocks was not a variable in this project's literature until a name
arrived from outside it.

**Four things the roadmap found that were not in the ask.** (1) The ladder's ordering axis is not
gain, it is **what each generation puts at risk** — and the two with the most capacity (G5 shape, G6
recursion) are both ruled out of R4 by ARM SYMMETRY rather than by evidence: `kasai2021deepshallow`
measures the optimal depth allocation as *sign-flipped* between AR and parallel decoding, and
`carballo2026recursivemdm`'s recursion trades against DENOISING STEPS, an axis the AR baseline does
not have. G4 is the last rung that is arm-symmetric. (2) The depth deficit is **not uniform across
the tiers** — main-150M sits 0.9 points below MobileLLM's own iso-parameter optimum while
stretch-372M is already near it, so it bites hardest on the run with no matched baseline. (3) On the
best-matched evidence (`shazeer2020glu`, `narang2021modifications` — same architecture, same
objective) **the activation is worth roughly twice what the depth is**. (4) Cross-attention K/V is
CONSTANT across a denoising trajectory because TARGET/BASE are never corrupted, so caching it is
exactly free and removes 31/32 of that term from sampling — the one item in the whole part that
cannot be wrong.

Four new findings: **F-16** (the missing-gold ceiling — **rewritten 2026-08-07 after the adversarial
pass refuted its first form**; see below), **F-17** (`resolve_device`'s silent CPU fallback — its
window CLOSED when the AR arm started 2026-08-07T12:37Z, so it now covers that arm's resumes),
**F-18** (per-target verified counts, before the FULL campaign — the one-line fix this row named),
**F-19** (the generation programme, explicitly *after* `[S17]`). They enter `tab:recs` as rows 1–3
and 20.

**F-16's retraction is on the record in the report, not silently fixed.** Its first form proposed
aligning stage-1 admissibility's premise filter with S3's as a free pre-R4 repair. GAP-RUNS-009
refuted it — a stage-1-only change is a no-op on every eval verdict, at stage 2 it widens ambient `A`
by 88,421 constants, and it breaks R1's floor (0.9076 → 0.8551) while lifting the headline. The
report now carries the retraction and the general lesson: **a change that lifts a ceiling on both
arms is not automatically safe, because R4's condition 1 is a FLOOR and the two move in opposite
directions.**

**The original ask, kept because it is the specification the sections answer to.** The report should
carry a section on ARCHITECTURE GENERATIONS. pilot-40M and main-150M
follow one pattern; that pattern is meant to evolve — MobileLLM, mHC and the other transformer/LLM
architectural evolutions that are *valid at our scale* — and the report should present the current
design as generation 1 of a series rather than as the design. Plus a convergence and
sampling-accuracy section for SCMD's models.

**What already exists and must not be rebuilt.** `scmd/report/` is M6 and the same `render()`
produces the live dashboard and the committed report. `doc/techreport/` §7–§8 already hold 16 ranked
proposals, all the maintainer's. `references/INDEX.md` Tier G is 198 entries across five lanes
(architecture 47, context 47, diffusion 43, pretraining 45, scaling 16) added specifically for the
P4/P5 build surface — **check it before adding a paper**; MobileLLM and mHC may or may not be in it,
and adding a duplicate key is what `test_refs_library.py` refuses.

**What the section would have to survive.** Tier G's own dissent: `narang2021modifications` is a
223M encoder-decoder under span corruption, iso-parameter, **five seeds**, where depth 6→24L spans
**0.026 nats, non-monotone** — less than a single activation change. Any generation-2 claim about
depth, norm placement or width has to be stated against that null, not against the papers that agree
with it. `tay2022scale`'s perplexity inversion is the other one to carry: a 143M encoder-scaled model
beat a 223M model downstream **on the worse pre-training loss**, which is independent corroboration
that selecting SCMD's architecture on validation NELBO picks the wrong model.

**Convergence/sampling accuracy — what is already measurable.** The loss curves are in the store and
`StoreView.series_pack` is the only correct reader (never a step row — a rare-class rate read off one
row gave 0.51× where the bucketed series said 0.774). Sampling accuracy has instruments already:
`tools/measure/demask_probe.py` (free vs oracle-length arms), `tools/measure/demask_recall_probe.py`
(four sampler variants as subclasses, never edits to `sample.py`), and `scmd/eval/smoke.py`'s
stratified pass@1. What does NOT exist: per-target verified counts in the pass@1 payload, so pass@2/3/4
are unrecoverable from a completed probe even though the draws were taken. **That is a one-line fix
and it should land before S17's FULL campaign**, or the campaign publishes one point of a curve it
paid to compute.

---

## 2. Sampling and dataset clarification

Three defects the smoke surfaced. All three are already MEASURED — this item is about deciding and
fixing, not about characterising.

**Missing gold premises — GAP-RUNS-008 and GAP-RUNS-009, `reports/gaps/S17.json`. CORRECTED
2026-08-07 — the adversarial audit refuted the mechanism this paragraph used to recommend.**
12,997 of 196,929 parsed blocks (6.5998%) have a gold proof citing a premise their own `BASE` does
not contain **[m]** node1, and the DOMINANT mechanism is **GAP-RUNS-009, the instance join-miss**:
`iter_blocks` selects blocks on the elaborator's `is_thm` while `deps_v3` was written over
source-keyword `parsed_pairs`, so **14,025 blocks (14,024 `instance`) have no deps record at all**
— 76.5% of the missing-gold rows, 7 of the 9 eval-draw findings, and 13,926 rows baked into
corpus_v2 with `BASE = ∅`. Over the population S3 actually extracted the rate is **1.67%**. The
earlier recommendation ("27.6% are the extractor and the verifier disagreeing — a rule alignment,
do it before R4") is **withdrawn**: `resolve_deps` never had a theorems filter (`Set` is a dep
1,028× in the committed `deps_v3`), the alignment would be a no-op on eval verdicts (stage 2
re-derives the same set inclusion), and applied at stage 2 it would widen the ambient theory by
88,421 constants and break R1's floor (measured: 7,123 `deps_removed_floor` rows flip
inadmissible→admissible, 0.9076 → 0.8551; 9,032 gold rows have an entirely-non-theorem dep set —
two different quantities, both recorded). The category
axioms (`Category.assoc` 310, `comp_id` 224) remain R7 — `usedConstants` re-extraction, changes
`corpus_id`, post-R4. A fourth mechanism (bare-root over-resolution, `sq`-class stage-1 false
positives) is on GAP-RUNS-008's corrected entry. Record: `tests/fixtures/missing_gold.json`
(now with the `join_miss` block); re-derive with `tools/measure/missing_gold.py --all` (CPU,
~50 s, runs beside a live training run).

**DECIDED 2026-08-07, both halves.** The R4 read is **disclosure only** — the pre-registered
sub-stratum `pass1_stratify_by_no_deps_record` stands, no exclusion. The corpus repair is
**GAP-RUNS-009 option (d)**: widen the EXTRACTION to `iter_blocks`' population so the 14,025 blocks
gain a real `BASE`, rather than narrowing the corpus and deleting them. Option (c) was refused on
the measured degeneracy of the population — 27.24% `where`-clause structure bodies, 60.24%
elaborator-generated `inst*` names, ~15% `inferInstance`/one-identifier proofs, and only 2.59% of
the names cited as a dep anywhere else — which makes dropping them a 7.22% cut of a
data-constrained corpus (C2) that barely touches the premise universe. **Phase 0 has LANDED and is
behaviour-inert**: `scmd.lean.extract.TARGET_POPULATIONS` is now the one definition of the
predicate (three spellings of it is what produced the gap), threaded through `deps_one`,
`build_gold` and both CLI commands with today's behaviour as the default; `deps-summary` over
`deps_v3` re-derives every S3 figure unchanged. **Phases 1–2 are node1 work behind the AR arm**:
a gold-oracle pre-flight over the widened population scored against `[S3].gold_oracle_min = 1.0` as
it stands (rule pre-registered in the ledger before the measurement exists — below 1.000 refuses
the pass), then `--population elaborator --out …/deps_v4 --no-resume` over all 8,169 files with the
purely-additive control, then corpus_v3. `deps_v3` and corpus_v2 are never overwritten and
corpus_v3 is **not** adopted for R4. Sequencing: `plan/P8-gate/caveats.md` §20.

**Follow-ups the 2026-08-07 audit leaves, sorted by who may take them.** Safe now, non-gated:
`missing_gold.py` gains the third stratum (`no_deps_record`) and an untruncated names emission so
the committed tool regenerates the extended fixture; a G1/G2 magnitude probe under
`tools/measure/` (sampler-subclass pattern, never edits `sample.py`). Maintainer, gated,
post-arm/pre-FULL: per-target `(n, c)` in the pass@1 payload (F-18); wiring or explicitly
pre-registering away the repair loop (its C3 repair-yield diagnostic has NO producer; the
headline is already `repair_rounds_headline = 0` by pre-registration); a seeded, device-routed
generator on the draw path (unseeded today — the 86-vs-83 artifact discrepancy is this defect
realised — and CPU `torch.multinomial` at ~1.7–2.0 s/call would cost the FULL campaign ~60–70 h
with the GPU idle, ~80× S16's candidate volume); a rev-consistency guard on `prepare_targets`'
source-slice recovery; the false comment at `scmd/eval/smoke.py:171-175` (`Decl.to_json` emits
`value_sep` unconditionally — S2's records predate the field); `cmd_s16_pass1` refusing to
overwrite a payload a committed report cites (append-once), with the payload's sha256 attested.
**The techreport's F-16 sites** (`02-corpus.tex`, `08-gaps.tex`, `09-recommendations.tex`)
restated the refuted mechanism; the F-16 rewrite is in flight in the maintainer's own edition
(item 1 above records the retraction) — verify at its commit that all three sites moved, not
only the finding body.

**Zero padding — two distinct facts that are easy to conflate.** (a) GAP-RUNS-006: 31.50% of
corpus_v2 rows carry ZERO gold slots, so there is nothing to select and C1's regime does not apply to
a third of the corpus; the decision taken 2026-08-05 was to report pass@1 stratified
(`[S17].pass1_stratify_by_gold_count`, pre-registered before either arm ran). (b) The `<pad>` FLOP
waste: mean premise is 34.483 tokens in an `Lp = 80` slot, so **56.9% of every encoder position is
`<pad>`**, and `enc_proj` — **71.3% of forward FLOPs at the pilot geometry** — is linear in memory
length. The GPU KB rates packing the largest unclaimed win at 1.866×. Its one unmeasured risk is
recorded there: `compile` contributes 1.19× *because* every shape is static, and real `cu_seqlens`
packing is not.

**Temperature.** §9 draws every candidate at 0.7 because `EvalProtocol.__post_init__` refuses `n > 1`
at temperature 0. **0.7 has never been swept.** It is a pre-registered protocol constant, so moving it
after seeing a pass@k is WR-20's move — a sweep has to be declared as its own report-only measurement
before the number it would change is read. Note the interaction that has already bitten once:
GAP-M3-004's `<pad>` leak was invisible at T=0 and 31× over gold length at T=0.7, and both R4 arms now
carry the argmax rule, so a temperature sweep must be run on BOTH arms or it unmatches the pair.

---

## 3. Architecture benchmarking — node1's 4090 has real headroom, and here is where it is

**The observation, made precise 2026-08-06 while the pilot ran at epoch 45:**

| | measured |
|---|---|
| `nvidia-smi` memory used | 20,816 MiB of 24,564 |
| `torch.cuda.max_memory_allocated` (the store's row) | **10.831 GB** |
| power draw / limit | **402 W of 600 W** |
| SM clock | 2,670 MHz |
| temperature | 77 °C |
| MFU | 0.5672 |

**Two things follow and neither is what the raw "21/24 GB" suggests.**

The card is **not** using 21 GB of model memory — it allocates 10.8 GB and the caching allocator
holds roughly twice that in reserve plus the CUDA context and the Inductor workspace. So the usable
VRAM headroom is much larger than it looks, and `[S16].peak_vram_gb_max = 11.533` is a bound on the
*allocated* figure, which is the right one. Raising micro-batch, `Lp` or `K` is affordable in a way
the `nvidia-smi` number hides. **Confirm with `torch.cuda.memory_reserved` vs `max_memory_allocated`
before acting** — this note infers the split, it does not measure it.

The card is at **67% of its power limit at 97% utilisation**, not thermally capped (77 °C against a
throttle near 83–88 °C) and not clock-limited. High utilisation with low power is the signature of a
kernel that is memory-bound or of gaps between kernels — and the shipped schedule is micro-16 ×
accum-4, so an optimizer step is FOUR micro-steps with a launch gap between each (459 ms measured
against 4 × 115.806 = 463 ms projected, which is exactly consistent). That is the first hypothesis to
test, and the `<pad>` waste above is the second.

**Tooling that exists.** `references/gpu/` is 12 notes and 23 findings pinned to this card;
`notes/optimizations.md` is the register and scores every proposal on four axes of which **three are
not speed** (does it change the computed values, does it break P5's bitwise resume, can it be applied
to one arm of R4 only). `tools/measure/gpu_probes.py` characterises the card, `tools/measure/arch_bench.py`
times SCMD's step, and `tools/measure/gpu_telemetry.py` (added 2026-08-05) samples the card via
`nvidia-smi dmon` while ALLOCATING NOTHING, so it can run beside a live training run without becoming
the contamination `notes/sustained.md` §2 records. **None of the three is a gate** —
`scmd/model/cli.py throughput` remains the only pass that may satisfy a `required_measurement`.

---

## 4. An industrial-scale benchmarking suite — 4 models/week, structure chosen by profiling

> **PLANNED 2026-08-09 → `plan/P14-tuning/`.** Per this file's own convention, an item that becomes a
> phase is replaced by a pointer. P10 takes the search programme: the axis grouping (which axes a
> short screen can rank and which need a faithful C2 miniature), the selection rule, and the
> architecture stage. Read `plan/P14-tuning/objective.md` before this row.
>
> **Two things P10 does NOT take, and they stay here.** (1) The supervisor/eviction question — a
> benchmark that a training relaunch must be able to evict is `daemon.py`'s intruder machinery
> pointed the other way, and it belongs with item 5's build half. (2) The `micro`-on-node1 decision:
> P10 runs laptop-only *by construction* (`config/hosts/node1.toml:51` does not list the tier), which
> is exactly what makes it ungateable, so the idle-time programme below needs a deliberate commit
> that restates that argument before it can use node1.
>
> **And the compile-warm-up hypothesis below is now half-measured**: 23.48 s cold against 2.78 s warm
> at micro on the laptop, from `step_metric` rows the committed sweeps already wrote. Cold compile at
> *pilot* geometry on node1 — the figure this item actually needs — is still unmeasured, and it is a
> ~3-minute run.
>
> **A prerequisite this item did not know it had**: GAP-RUNS-013. Both committed sweep batches ranked
> an early transient, because `--steps` caps how many steps run and not what the cosine is scheduled
> over. Any benchmark that caps steps inherits it.

**The target.** Four models trained per week, each ~1.5 days, structure selected by a
profiling/expressivity benchmark rather than by judgement. A benchmark run needs only a few hundred
steps to be statistically meaningful, so node1's idle time absorbs it: 4 × 1.5 d = 6 d of training
leaves ~1 day idle = 1,440 minutes, which the maintainer's arithmetic converts to ~1,000 candidate
structures.

**That arithmetic implies ~86 s per structure, and the binding cost is COMPILE, not the steps.**
At the pilot geometry a micro-step is 115.806 ms **[m]**, so 300 micro-steps is 34.7 s — inside
budget. `torch.compile` warm-up is not: it is paid once per distinct graph, and a sweep over
structures is a sweep over distinct graphs. Three ways out, none free, and picking between them is
the first design decision of this item: run the sweep UNCOMPILED and translate with the KB's measured
1.516× (relative ranking may survive even if absolute numbers do not — **that is an assumption to
test, not a fact**); cache Inductor artifacts across structures that share a graph; or cut the step
count and accept a noisier read. Measure the warm-up before choosing — it is one run.

**An expressivity probe already exists and should be the starting point, not a new invention.**
`scmd.model.sample.overfit_batch` is `[S10]`'s gate: train ONE batch to memorisation and decode it
back exactly, reporting `final_loss`, `steps_to_target`, `converged` and `n_exact` over a fixed
budget. It runs on CPU in <400 steps. Its docstring already records the design lesson a sweep would
otherwise re-learn: **the full budget is always spent**, because stopping at the crossing makes the
reported loss always land just under the bar (0.0470 / 0.0480 / 0.0491 over three seeds — a
measurement of the stopping rule, not of the model). Any expressivity score in this suite must have
the same property.

**Three constraints this suite inherits and must not break.**

- **`status` is computed, never authored**, and a benchmark is not a gate. A structure sweep produces
  report-only rows; it can inform a threshold and it cannot satisfy a `required_measurement`.
  Choosing an architecture *after* seeing which one wins is fine — choosing a THRESHOLD that way is
  WR-20's move.
- **The laptop is not a benchmarking host.** Every figure must be node1's, and
  `tools/measure/demask_probe.py`'s refusal (`--force-local-gpu` to override) is the pattern.
- **Idle time is not free time while R4 runs.** A benchmark sharing the card reads exactly like a
  thermal curve, and the power column is the tell — this has bitten the GPU KB twice, once on the
  thermal probe and once on a whole probe group whose committed fixture was ~2.2× slow until the owed
  second draw caught it. `gpu_telemetry.py` exists to make the coexistence checkable; the suite must
  either hold the card exclusively or attest `foreign_compute_apps` on every draw.

---

## 5. A run that survives losing the card — added 2026-08-07 by an incident

**What happened.** S17's pilot arm died at **32.58 h**, epoch 96 of 100, on `Xid 79, GPU has fallen
off the bus` — followed by `Xid 154 … recovery action changed to 0x2 (OS Reboot)`, which is the
driver declaring that no in-process recovery exists. Full record in
`references/gpu/notes/sustained.md` §5 (finding 24) and `references/gpu/OPEN.md` **G-11**, which is
where the design questions live; this row exists only so the item is on the post-it with the other
four.

**AND IT IS NOT THE GPU'S FAULT, WHICH CHANGES WHAT THIS ITEM IS.** The reboot then **failed** at
Q-Code **52** — AMI's *"Memory initialization error"* — and cleared only after cutting the PSU
switch, which a warm reboot's rails cannot explain. That is the **second memory-detection failure in
five days** (08-03 was a DIMM going missing), on a box with **no misconfiguration to blame**: BIOS
2107, microcode 0x133, RAPL at Intel's 253/253/380 W defaults, DRAM at its **JEDEC** 5600 MT/s @
1.1 V rather than XMP. Ranked causes are **PSU** first (one story covers the GPU leaving the bus, the
memory-init failure and the AC cut) then **i9-14900K Vmin-shift degradation** (the exact affected
part; POST memory-training failure is a documented late symptom, and the CPU hosts the PEG root port
the 4090 hangs off — and microcode 0x133 prevents further degradation without reversing what has
happened). The memory is **non-ECC**, so a marginal period corrupts *silently*.

**So this item is now two items, and only one of them is a build.** Diagnosis comes first and is not
optional: R4's pair needs **75.6 h** from a machine that failed at 33 and cannot detect a memory
error. Cheapest discriminators in order — overnight **Memtest86+**; DRAM down a notch to
**5200/4800** (2× dual-rank 48 GB is the demanding end for an RPL IMC, where a degraded one fails
first); reseat or replace the **12VHPWR and PSU cabling**, then the PSU. **An unattended restart
built before that answers makes things worse**, because it would relaunch into a marginal box.

**The arithmetic that makes it worth planning.** The checkpoint cadence capped the *work* lost at
**11.4 minutes**. What nothing capped was the *wall time*: node1 sat with a dead GPU for **3 h 48 m**
and then idle again after the reboot until a human looked — 20× the work loss, and it would have been
the same 3 h 48 m if the fault had struck at epoch 3. Against a **1.57-day** AR arm still to run,
that is the exposure.

**A defect this incident exposed, and it is the dangerous one.** `resolve_device`
(`scmd/train/run.py:495`) ends `return "cuda" if torch.cuda.is_available() else "cpu"` — a **silent**
fallback. With the card gone, a relaunch of the matched-AR arm resolved to `cpu`, and the only thing
that stopped it from training **R4's baseline on CPU and reporting it as the baseline** was the
unrelated `perf.flex_cross_attention` guard at `run.py:1134`, which refuses a non-CUDA device for a
*performance* reason. **With that flag off, the arm runs — slowly, and produces a garbage
comparison that nothing downstream would flag.** R4 is the gate that kills the project, so a
baseline that quietly trained on the wrong device is the worst available failure. A real device
precondition belongs *before* the fallback, not downstream of a perf flag; `check_host_allows`
already exists one function below and already exempts CPU runs deliberately, so the shape is a
`require_cuda`-style spec key rather than a new mechanism. **Small, and it should land before the AR
arm runs whether or not anything else on this list does.**

**What must not be assumed while planning it.** One fault in one 4.3-day uptime is **n = 1** — an
existence proof, not a failure rate. And the metrics stream showed **no precursor whatsoever**
(`step_ms` mean 458.68 with no trend, VRAM flat to three decimals, 77 °C), so "restart if the run
looked healthy" is not implementable from the run's own rows; a GEMM smoke test is (63 s, 159.5
TFLOPS is the reference). G-11 lists the four decisions this needs, including the one that reaches
back into item 4: a supervisor that relaunches training must be able to evict a benchmark, which is
`daemon.py`'s intruder machinery pointed the other way.

**WITHDRAWN 2026-08-11 — the diagnosis half only, by executive decision, risk accepted.** The
DIAGNOSE-FIRST list above (Memtest86+, DRAM downclock, PSU/cabling) was never executed, and the
maintainer's dated decision beside `[S18.thresholds]` in `config/gates.toml` records that it will
not be: the hardware risk on non-ECC memory with two POST memory-detection failures on record is
accepted in favour of calendar time, for the corpus_v3 pilot and the main run both. That line is
the recorded skip-decision WR-83 said was missing — the finding closes against a decision, not a
diagnosis. **The build half stands unchanged** (the restart path, and F-17's `resolve_device`
silent-CPU-fallback fix, which remains the cheapest item on this list).

---

## 6. Checkpoint retention destroyed a curve, and will again — added 2026-08-08

**A measured, irreversible loss, and the cheapest possible fix.** `configs/pilot40m.toml` ships
`ckpt.retain = 16` with `pin_first = 16`, and `ckpt.prune` unlinks all three files of everything
outside those windows. The S17 SCMD arm therefore has checkpoints for **epochs 1–16 and 85–100 and
nothing between**: epochs 17–84 are gone, and only a 33.7-hour retrain would restore them. The
held-out loss curve built on 2026-08-08 consequently has a permanent hole exactly where "when did
the generalisation gap open" would be answered.

**What is already done about it, and it is not a fix.** A read-only `rsync` mirror was started on
2026-08-08 while the AR arm was at epoch 31, and it now holds **72** AR checkpoints against node1's
32 — so ~40 epochs exist ONLY on the laptop, and the AR arm's curve can be dense where the SCMD
arm's cannot. That is a rescue of one run by a shell loop somebody happened to start, which is
exactly the kind of thing that should not be load-bearing.

**Already measured:** 944 MB per checkpoint; 100 epochs = 92 GB; the laptop has 1.8 TB free and the
link runs at 52 MB/s, so a full mirror is ~30 minutes spread over a run. `configs/micro.toml` was
written on 2026-08-08 with `retain = 64` for this reason.

**What a plan would decide:** whether `retain` rises on the run configs (cheap, and a config change
that moves `config_hash`, so it lands with the `[eval]` table); whether the mirror becomes a
supervised job rather than a loop; and whether `pin_first`/`retain` should be expressed as "keep
every Nth epoch" rather than two windows, which is what actually preserves a curve.

---

## 7. R4's verdict has no implementation — added 2026-08-08

**This is the critical path and it is CPU work.** `[S17]` declares six required measurements —
`gate.deps_removed_ratio`, `gate.mcnemar_p`, `gate.pass1_gap_pp`, `gate.novel_premises_gap_pp`,
`gate.shuffle_identical_frac`, `gate.opaque_rel_drop` — and **none of them is computed anywhere in
the repo**. `mcnemar` occurs once in all of `scmd/`, at `scmd/train/cli.py:597`, where `r4-declare`
writes the RULE into the comparison table; nothing computes the statistic. There is no `s17-*` make
target. `MetricStore.decide_comparison` exists, is tested, and has no CLI caller.

**So the matched-AR arm landing does not unblock R4.** Two independent passes reached this on
2026-08-08 — `doc/pm-dashboard.md`'s design findings and `plan/queue/2026-08-08-overnight.toml`'s
header — and both stated it as a day of building rather than a night of running.

**Already measured / already built**, so a plan starts from here rather than from zero: the pass@1
probe exists and is seeded (`scmd.eval.cli s16-pass1`, `--dump-candidates`, per-target `(n, c)`);
the five §9 ablations run (`scmd/eval/ablations.py`); the pre-registration is committed and
auditable from a clone (`tests/fixtures/r4_prereg.json`); and `[S17.thresholds]` pins every bound
the verdict reads.

**What a plan would build:** a McNemar over the two arms' PAIRED per-target outcomes on one target
set; the four `pass1_gap` rows including the three splits; the two ablation rows; an `s17-gate`
target writing `measurements.json`; and a `decide_comparison` caller. Plus the report-only rows
already pre-registered for it — the MDE, the discordant fraction, the ambient floor's three, and
`pass1_stratify_by_no_deps_record`, whose corpus half is computed and whose candidate half is not.

**One thing to settle first, because it changes what the verdict reads:** WR-71. Both arms carry
`is_gate = 0` and `finished_at = NULL`, so `decide_comparison`'s own guard cannot fire, and the
pre-registration holds by timestamp rather than by mechanism.

**SCHEDULED 2026-08-09 (evening, on WORK_REVIEW's thirteenth edition): one day of building, one
night of running.** The night queue is committed as the plan of record —
`plan/queue/2026-08-10-night-node1-r4-verdict.toml` — and its header pre-registers the interface
the day must provide, in WR-11's sense: the argv are pinned before the code exists, so building to
them is compliance and deviating from them is a diff.

**DAY 2026-08-10 — the build checklist, in dependency order:**

1. **Settle WR-71 first** (it changes what the verdict reads). The preferred fix (a systemd
   `ExecStopPost=finalize`) needed a live run and both arms are done, so the choice is between a
   documented one-off backfill of `finished_at` for the two arm rows (marked as a backfill in
   `notes`, never silently) and amending `decide_comparison`'s guard to accept a terminal-checkpoint
   witness (step 263,800 event) in place of `finished_at`. Either way the decision lands in its own
   commit and `tests/fixtures/r4_prereg.json` re-snapshots after it.
2. **Pin the target sets**: `r4-targets-{file,temporal,novel_premises}.jsonl`, seeded draws from
   the three-way hold-out, sizes per `[S17].n_theorems_min = 1000` read against
   `plan/P8-gate/objective.md`'s protocol (whether 1,000 is per split or the headline set is that
   document's call — resolve it there, in writing, before drawing). Committed like
   `stageA-names.jsonl` so the draw is an input (the gold-oracle lesson).
3. **`s17-pass1`**: the pass@1 surface that reads n, temperature and steps from
   `[S17.thresholds]` rather than stamping them as diagnostic overrides (`s16-pass1 --draws`
   deliberately stamps; the gate row must not be built from a stamped payload). Flags per the
   queue's argv: `--arm`, `--run`, `--config`, `--names-from`, `--ablation
   {deps_removed,base_shuffled,opaque_names}` (wrapping `scmd.data.ablate`, `acknowledged=True`,
   through the same assembly path training used), `--paired-draws` for the shuffle arm,
   `--out`/`--dump-candidates`. Verification inline via the S3 verifier at **8 workers** (the S15
   lesson: 16 OOMs node1; 8 is 2× faster).
4. **`s17-gate`**: computes the six `gate.*` rows from the payloads — paired per-target outcomes →
   exact McNemar (`gate.mcnemar_p`), the headline gap (`gate.pass1_gap_pp`), the novel-premises gap
   (`gate.novel_premises_gap_pp`), the two ablation rows (`gate.deps_removed_ratio` with its
   absolute-pp companion, `gate.opaque_rel_drop`), `gate.shuffle_identical_frac` from the paired
   draws — writes `measurements.json`, plus the pre-registered report-only rows (MDE at the
   realised discordant rate, the paired CI, the ambient three).
5. **The `decide_comparison` caller** (`r4-decide`): reads the three `r4_pass1_*` comparison rows'
   pre-registered rules, writes the verdict with `evidence_json`, refuses if any input payload is
   stamped or missing.
6. **The durable guard WR-79's Close-by names**: an S17
   `test_every_required_measurement_key_can_be_emitted` — or the generic guard promoted — so the
   next stage cannot declare a row nothing computes. Plus a `reports/gaps/S17.json` entry for
   WR-79 itself, owner and release condition, so the ledger holds the obligation until the code
   lands.
7. **Re-run `supervisor check --live` on the night queue** after 1–6 land; only then does the
   22:00 hand-off arm it.

**NIGHT 2026-08-10 → 11** — the queue (see its header for the budget arithmetic): both arms'
headline payloads first, then novel_premises, then temporal, then the ablation arms, verdict at the
end, board at dawn. The horizon guillotines the tail into a follow-on night rather than shrinking
the protocol — `n = 64` is pre-registered and a smaller n quietly substituted is exactly what
`pass1_payload_records_seed`/stamping exists to prevent.

**What the verdict will probably say, written down before it runs:** the 200×4 evidence is −7.375 pp
against a `pass1_gap_pp_min` of +2.0, so the expected reading is a FAIL on conditions 2–3, whose
pre-registered action is *"kill before the main run"*. If that is the reading, it is the stage's
deliverable, not its failure — and the §8 decoder-defect thread plus `du2026a3`'s any-order
argument are the pre-registered places to take the question next.

**DISCHARGED AND SUPERSEDED, 2026-08-11.** The build half of this item LANDED on 2026-08-10 —
`scmd/eval/verdict.py` computes all six `gate.*` rows, `s17-pass1`/`s17-score`/`s17-gate`/
`r4-decide` exist in `scmd/eval/cli.py`, `tools/measure/r4_targets.py` pins the target sets
(`de5ec9e`, `068f46b`) — so this item's opening sentence stopped being true a day after it was
scheduled. The run half was cancelled: the pooled campaign (revision 3) sampled the AR file arm
from 2026-08-10T18:16Z until 2026-08-11, when the **executive decision retiring R4 as
mis-specified** stopped it mid-flight — all 15 jobs are terminal `cancelled` in node1's queue log,
and the queue file carries the annotation. The verdict was never computed and is no longer owed;
the producers stay in the tree, runnable by a later decision. Authority: the retirement block
above `[S17]` in `config/gates.toml` (pre-registration row 16) and `plan/plan.md`'s 2026-08-11
decision section. Steps 1 (WR-71) and 6's ledger half were overtaken by the retirement and land
with the next audit, not with a run.

---

## 8. The pilot pass@1 reads against SCMD, and the largest identified cause is a decoder defect — added 2026-08-09

**The measurement.** Both S17 pilot arms, same host, same 200 pinned targets, same seed, `n = 4`:
**SCMD 0.10750 · AR 0.18125**, gap **+7.375 pp to AR**, paired McNemar b = 6 / c = 17, exact
**p = 0.0347**. `doc/r4-pilot-comparison.md` is the reading, with eleven tests over a counts-only
fixture. **This is not R4** — R4 draws `n = 64` over 1,000 theorems — and nothing pre-registered
moved because of it.

**Why it belongs here rather than in a gate document.** The gap decomposes into a term that is about
decoding and a term that is about proving, and on this draw the first dominates:

- The SCMD arm fails to produce **parseable** Lean on ~3× as many draws as the AR arm (robust across
  three definitions of "parse failure"; the level ranges 31.9%–56.5%, the ratio 3.15×–3.86×).
- **GAP-M3-005 is one-sided and total**: 194 of 800 SCMD draws (24.25%) leave content alive after
  their first `<pad>`, which `render_proof` deletes, and **none of the 194 succeeds**. The AR arm
  has **zero** such draws — as a *count*, not by mechanism. That entry had this backwards
  ("direction UNDECIDED", "every measured proxy leans the other way") and now says so.
  **CORRECTED 2026-08-09**: this bullet read *"by mechanism, since `ArSampler` keeps `nxt` only where
  `greedy != pad`"*, which inverts the guard. `honour_pad_argmax` forces `<pad>` where the **argmax**
  is `<pad>` (`scmd/model/sample.py:735`) and leaves the **draw** alone where the argmax is content
  — so the AR arm commits a drawn `<pad>` at a content-argmax position exactly as the diffusion arm
  does, and `done` never fires because `eos_id` is `None` everywhere. The empirical 0/800 stands; the
  mechanism claimed for it does not, and family A's AR half is therefore a real change.

**What that means for ordering.** Item 7 (R4's unimplemented verdict) is still the critical path and
is unchanged. But a full `n = 64` campaign run before the splice is addressed would spend ~24% of one
arm's draw budget on candidates that cannot succeed by construction, and would be measuring the
sampler as much as the model. The repair is a decoder change, not a retrain, and both arms would need
re-scoring under it — the matched-pair rule `plan/P8-gate/caveats.md` §20 already states.

**Three options, none chosen here, all the maintainer's.**

1. **Commit `greedy` when the draw returns `<pad>` at a content-argmax position** (or re-mask it) —
   GAP-M3-005's own two candidates. Bitwise inert at `T = 0`, so S10/S11 fixtures cannot move.
2. **Refuse to RENDER a proof with content after its first `<pad>`.** Cheaper, changes no sampler,
   and converts a silent splice into a scored failure. It is a different question — honesty of the
   render versus correctness of the draw — and it does not recover the lost draws.
3. **Neither, and disclose.** The campaign runs as pre-registered and the report carries the
   asymmetry. This is the only option that touches nothing, and it is not obviously wrong: a defect
   measured and disclosed is not the same as one that biased a result silently.

**One number for whichever is chosen**: if the 194 spliced draws scored at the arm's own unspliced
rate (0.1419), the arm lands near **0.1419** — closing roughly half the 7.375 pp, not all of it.
Arithmetic on this draw, not a prediction.

**Two things that do not have a comfortable reading and are not explained by the above.** The AR
arm's advantage is *larger* on `has_gold` (2.20×) than on `zero_gold` (1.41×) — `has_gold` is C1's
own regime — and 308 of the SCMD arm's 452 parse failures have no splice at all and no filed cause.
That second one is **R6/R8** arriving as a measurement rather than a risk-register entry.

---

## 9. The techreport is owed a sync, and two drafts of it exist — added 2026-08-16 by the reconciliation

**What is owed.** `doc/techreport/` (LaTeX, built PDF, Dropbox copy) still presents R4 as the live
kill gate and F-20 as computed-nowhere — WORK_REVIEW **WR-108** (edition 13b, filed as WR-88; the
techreport half of the same shape node1's WR-88/WR-93 file for other documents). The `techreport-sync`
skill is the procedure: reconcile against `gates.toml`/SCOREBOARD/ledgers/WORK_REVIEW, re-stamp to
the commit carrying the corrections, rebuild, refresh Dropbox.

**What exists, and must not be duplicated a third time.** Two `techreport-sync` passes ran on
2026-08-14 without seeing each other, on the two lineages of `corpus/v3-multilibrary` that only met
at the 2026-08-16 merge (`76bc9af`):

- **Draft A** — node1, 08:20 UTC, stamped `bc1f02a`: nine modified `sections/*.tex` plus a NEW
  `sections/21-after-gate.tex` (`\input` after the sampler campaign, before the appendices; the retirement, the three
  priorities, corpus_v3, S18, the RL module), `\wrfind{}` in node1's numbering. **UNCOMMITTED, in the
  working tree of both hosts** as of the reconciliation.
- **Draft B** — laptop, 14:35 UTC, stamped `db3d915`: eleven files, the retirement told inside
  `07-evaluation.tex` (`sec:eval-retired`), the freeze-window rule restated in `10-roadmap-arch`
  and `12-g1`, `\wrfind{WR-88}`/`WR-91` meaning edition 13b's WR-108/WR-111. Kept as
  `doc/techreport/DRAFT-B-laptop-2026-08-14.patch` (untracked, both hosts; header explains how to
  apply it) — not hand-spliced into draft A, because two competing designs of the same sections
  cannot be merged honestly without building the PDF and reading it.

~~Neither draft was built.~~ **Corrected 2026-08-17: draft B WAS built and shipped** — the 128-page
`scmd-techreport-2026-08-14.pdf` in the maintainer's Dropbox is draft B's build (stamped `db3d915`,
byte-identical to the laptop's `build/`); draft A was never built. Whichever merge ships, its stamp
moves to the commit that carries it (the two-commit design `8481707`/`829832d` established), and
WR-108 closes in that commit.

**DONE 2026-08-17 — `0d2238e` (the merge + the catch-up to `bf555dd`: main-150M finished and is
pointer-blind, GAP-RUNS-016; the S27–S29 correction ladder; P13/S25/S26; the reconciliation's WR/gap
renumbering) and `14d7ab2` (the re-stamp), built on the laptop, 140 pp, published as
`scmd-techreport-2026-08-17.pdf`.** The two drafts were merged mechanically (3-way per file against
HEAD, 17 conflict hunks in five files, resolved by hand); draft A's appended `sec:after` is the
narrative home and draft B's four pure-gain hunks (§10.2 rule-2 expiry, G1's freeze card, the
glossary registers, F-17/`require_cuda` landed) plus its `tab:p256` came across verbatim, with its
edition-13b numbers renumbered (WR-88→WR-108, WR-91→WR-111, GAP-M2-015/016→018/019). Both drafts
remain recoverable: draft A in node1 `stash@{0}` (and as the working-tree copies node1's checkout
still carries — discard them with `git checkout -- doc/techreport && rm
doc/techreport/DRAFT-B-*.patch doc/techreport/sections/21-after-gate.tex` before pulling), draft B in
laptop `stash@{0}` and the shipped 08-14 PDF.
## 10. The training round is reviewed, and the tuning half is a phase now — added 2026-08-09

**`doc/training-retrospective.md`** answers the three questions the first round posed, each as a
pointer rather than a restatement: C2 measured for the first time (14.7× degradation ratio, ≥10×
useful epochs); *"did we train long enough"* **closed for both arms in opposite directions** — SCMD
+0.71% past its own best, AR **+108.49%** past its epoch-8 best; and 14 of `A-provenance`'s 42
hyperparameter rows are contradicted, inconsistent or untested.

**The new finding is GAP-RUNS-013 and it retires two rankings and qualifies a third.**
`total_steps = steps_per_epoch × epochs` is a config property (`run.py:415`) that `--steps` never
touches (`run.py:1330`), so both committed sweep batches and S16's 3e-4-vs-6e-4 smoke ended at
**≥ 99.98% of peak LR** — every LR and warmup comparison this project owns measured an early
transient. The two LR comparisons **disagree in direction**. Not a bug in `--steps` (decoupling is
correct for `--resume`); the fix is an `optim.schedule_total_steps` key, and it is the cheapest
unblocking change in the training half.

**Two structural facts behind the provenance table, both Stage-0 work for P10.** `betas`/`eps` are
hardcoded at `loop.py:274-275` and absent from `_SCHEMA`, so β₂ = 0.95 — the row that is
*inconsistent by 50×* with `warmup = 2000` — is not merely unswept but **unsweepable**. And decoder
dropout is specified at 0.1, has **no `nn.Dropout` anywhere in `scmd/`**, and `A-provenance.tex:40`
records 0.1 as its shipped value — against `xue2023repeat` measuring dropout at **+1.2 under
repetition**, SCMD's exact regime.

**The KB half**: `references/STATUS.md` grades what each claim rests on, and the shape is the
argument — the card and the toolchain are **P**inned, C1 is **L**iterature-only, C3 is unpinned, and
everything about the training runs is grade **A**: six fixtures read by recomputing tests and written
by **nothing**. `references/OPEN.md` gives the paper library the ledger both measured KBs always had.
The remaining KB work is `references/train/` — the measured training KB — whose evidence base is
those six orphan fixtures.

---

## Ordering, if it helps tomorrow

**P10 does not contend with node1, and that resolves the conflict this section used to imply.** Its
stages 0–4 run at the `micro` tier, which `config/hosts/hyperlolipop.toml:61` allows and
`config/hosts/node1.toml:51` does not — so the tuning programme can proceed in full while the
diagnosis below is pending. What it contends with is **maintainer attention**, against item 7; the
file sets are disjoint (`tools/sweep.py`, `run.py`'s schema, `layers.py`, `micro.toml` against
`scmd/eval/`, `metrics.py`'s `decide_comparison`, the Makefile), so the two can be worked
concurrently without a merge hazard.

**Item 5's diagnosis half is now ahead of all of these and ahead of R4 itself.** It is the only one
whose cost is paid in calendar days rather than in work, the only one that is a hardware question
rather than a software one, and the only one where proceeding without it risks a *silently wrong*
result — non-ECC memory that has failed detection twice does not announce a corrupted 75.6-hour run.
It is also the one the maintainer cannot delegate. Its build half (the restart path) sits *after*
the diagnosis, not before.

~~Item 2's first mechanism (the extractor/verifier premise-filter mismatch) is the only one of the
four that touches R4's own numbers~~ — **WITHDRAWN 2026-08-07 by the adversarial audit** (see
item 2's corrected paragraph and GAP-RUNS-008/-009 on `reports/gaps/S17.json`): the mismatch does
not exist, the alignment would be a no-op on eval verdicts, and taking it at stage 2 would break
R1's floor. Nothing cheap lifts the pass@1 ceiling before S17 reads it; the honest instruments are
the disclosure (GAP-RUNS-005) and the stratification, extended by GAP-RUNS-009's sub-stratum
decision, which must be pre-registered before the pair's numbers are read. Item 3 is
measurement, costs no GPU while the pilot runs (`gpu_telemetry.py` allocates nothing), and feeds
item 4. Item 4 is the largest and depends on 3. Item 1 is reporting and depends on nothing.

**Updated 2026-08-07.** Item 1's two sections are written and the item is down to the mHC library
entry. The report did not change the ordering above, but it did put numbers on it: item 2's first
mechanism is **F-16** and item 4's design surface is **F-19**, both with the constraint that a
benchmark can never satisfy a `required_measurement`. It also added a row that outranks everything
here except item 5's diagnosis — **F-17**, `resolve_device`'s silent CPU fallback, which is small,
independent of every other item, and the difference between a baseline that failed loudly and one
that trained on the wrong device and reported the number. **Note 2026-08-07, after the audit:
F-16's first form is withdrawn (GAP-RUNS-008/-009); its rewrite is in the maintainer's
techreport edition, and item 2's follow-ups block names what to verify at its commit.**

**RE-CUT 2026-08-11 by the executive decision** (`plan/plan.md`, "The 2026-08-11 executive
decision — R4 retired, method-first"). The two paragraphs above are kept as history; neither
ordering stands. Item 5's diagnosis half is withdrawn (risk accepted) and item 7 is discharged and
superseded — see their own dated updates. What ranks now is the decision's three priorities:
**(1)** the corpus_v3 pilot (P10's S21d/S21e, then the v3 pilot phase), **(2)** the RL/GFN
denoising-policy module (CPU build, concurrent with the GPU runs), **(3)** main-150M on corpus_v2
(S18, authorised by the decision, after priority 1 on the card). Of this file's residue, **F-17
(`resolve_device`) is the one item that should land before any of the three** — it is small,
orthogonal, and every priority above it launches multi-day GPU runs on the box it protects.
