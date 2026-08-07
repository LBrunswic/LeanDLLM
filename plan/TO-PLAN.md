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

**BOTH SECTIONS ARE WRITTEN (2026-08-07), and this row now records what remains rather than what is
asked.** `doc/techreport/` is re-emitted at `790e2fa`, 45 → 57 pages, with **§3.6 "Generation 1, and
the generation-2 surface"** (the shipped architecture restated as generation 1; a four-family
candidate table drawn only from Tier G's own entries; the `narang2021modifications` null stated
first; and the two rules that bound the surface — nothing selected on NELBO, and no generation-2
change may land *between* R4's two arms) and **§6 "Convergence and sampling accuracy"** (the three
smoke arms, the R8 peak-vs-sustained split, R9 read off `series_pack`, the 32.58 h fault, the pad
geometry, the sampler trichotomy, the exact `P(gold | T)` instrument, and the 0.915 harness
ceiling). Four new findings fall out: **F-16** (the extractor/verifier premise-filter mismatch,
free, before pass@1 is read), **F-17** (`resolve_device`'s silent CPU fallback, before the AR arm),
**F-18** (per-target verified counts, before the FULL campaign — the one-line fix this row named),
**F-19** (the generation-2 programme, explicitly *after* `[S17]`). They enter `tab:recs` as rows
1–3 and 20.

**What is still owed on this item, and it is one thing.** *mHC has no library entry* — no bib key,
no note, no archived PDF — and the report says so in §3.6 rather than citing it: the citation rule
needs a verbatim quote, which needs the PDF. MobileLLM was already in Tier G as `liu2024mobilellm`.
Admitting mHC costs one fetch, one `references/notes/` file, one `scmd.bib` entry and one
`INDEX.md` row, after which `test_refs_library.py` checks the four against each other.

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

**Missing gold premises — GAP-RUNS-008, `reports/gaps/S17.json`.** 12,997 of 196,929 parsed blocks
(6.5998%) have a gold proof citing a premise their own `BASE` does not contain **[m]** node1. It is
the corpus, not the eval draw (the draw's 4.50% is 1.1 sd from the corpus rate). Stratified: zero-gold
rows 17.18%, has-gold rows 1.83%. **Three separable mechanisms, and only one is worth doing before
R4**: 27.6% of the missing citations are not THEOREMS at all (`Set`, `IsIso`, `asIso`) and are the
extractor and the verifier disagreeing — a rule alignment that changes no corpus byte. The category
axioms (`Category.assoc` 310, `comp_id` 224, `id_comp` 162) are R7 and need `usedConstants`
re-extraction, which changes `corpus_id`. Record: `tests/fixtures/missing_gold.json`; re-derive with
`tools/measure/missing_gold.py --all` (CPU, ~50 s, runs beside a live training run).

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

---

## Ordering, if it helps tomorrow

**Item 5's diagnosis half is now ahead of all of these and ahead of R4 itself.** It is the only one
whose cost is paid in calendar days rather than in work, the only one that is a hardware question
rather than a software one, and the only one where proceeding without it risks a *silently wrong*
result — non-ECC memory that has failed detection twice does not announce a corrupted 75.6-hour run.
It is also the one the maintainer cannot delegate. Its build half (the restart path) sits *after*
the diagnosis, not before.

Item 2's first mechanism (the extractor/verifier premise-filter mismatch) is the only one of the four
that touches R4's own numbers — it lifts the pass@1 ceiling on both arms equally, so leaving it in
place compresses the signal the gate is trying to resolve. It is CPU work and it is small. Item 3 is
measurement, costs no GPU while the pilot runs (`gpu_telemetry.py` allocates nothing), and feeds
item 4. Item 4 is the largest and depends on 3. Item 1 is reporting and depends on nothing.

**Updated 2026-08-07.** Item 1's two sections are written and the item is down to the mHC library
entry. The report did not change the ordering above, but it did put numbers on it: item 2's first
mechanism is **F-16** and item 4's design surface is **F-19**, both with the constraint that a
benchmark can never satisfy a `required_measurement`. It also added a row that outranks everything
here except item 5's diagnosis — **F-17**, `resolve_device`'s silent CPU fallback, which is small,
independent of every other item, and the difference between a baseline that failed loudly and one
that trained on the wrong device and reported the number.
