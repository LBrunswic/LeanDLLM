# LeanDLLM — SCMD

## What this project is

**SCMD** (Set-Conditioned Masked Diffusion) is a proposed from-scratch, Lean-in/Lean-out masked
diffusion prover. Input: a `TARGET` Lean statement plus `BASE`, a list of premise statements carrying a
**sufficiency guarantee** (a proof of `TARGET` exists using only `BASE` + a frozen ambient theory `A`).
Output: Lean proof source. Training instances are manufactured from mathlib4 by taking a theorem, its
source-level dependencies as `BASE`, and padding with distractors.

Current state (2026-08-03): **Track A's BUILD IS COMPLETE — P0…P6 all have every stage on the
board, nineteen reports, `reports/SCOREBOARD.md` authoritative and read first.** Three stages are
RED and each is RED on purpose, with its red rows named and routed: S7 (a gate measuring a
withdrawn construction), S8b (two rows whose rules `[S8b]` §1b pre-registered) and S9 (one
`xfail(strict)` row, GAP-M3-003, whose pilot tier — the arm R4 gates on — is 1.000000).
**What remains is the pilot + matched-AR pair itself** — R4 needs ~4.8 days of continuous
uptime on node1 (the 2026-08-03 crash was the maintainer's own tinkering, not an unexplained
fault — stated 2026-08-03). **Two operational facts from the S15 close that cost real time and must not be rediscovered.**
**(1) A verification REPL worker is not a corpus REPL worker, and 16 of them OOM node1.**
`recommend_workers` measures the CORPUS pool at 13.98 GB total for 16, because mathlib's ~5.8 GB of
oleans are mmapped and SHARED (marginal Pss 0.87 GB). A verification worker instead RETAINS every
header environment it elaborates — anonymous memory, shared with nothing — and 16 of them killed a
worker at `anon-rss 8.3 GB` plus user `systemd` units. **8 workers is the figure, and it is also
2x FASTER**: 30.789 checks/s at peak 10 GB against 15.5-23.7/s at peak ~80 GB. Past the memory
cliff, more workers is slower, and the throughput row is what says so.
**(2) The gold-oracle DRAW was code-dependent.** Regenerating `gold_oracle.jsonl` after an
extractor change produced 200 declarations sharing ZERO rows with the committed set — and a control
build at the change's parent reproduced the NEW draw, so the drift was latent, not caused by it. A
moving draw silently voids every test keyed to declaration NAMES (`test_v2_containment_in_v1`
paired nothing). The draw is now an INPUT: `gold-fixtures --names-from <committed fixture>`
re-extracts exactly the committed set. Use it for any future regeneration.

**Six things S16's pre-flight found in one afternoon, each of which would otherwise have been paid
for in GPU-days.** The pattern behind all of them: **run a short REAL run before a long one, and
profile before building the fix a gap prescribes.**

- **A synthetic test source can hide an entire module's data contract.** Every test in
  `test_train_run.py` uses `SyntheticSource`, which builds torch tensors directly and hands the loop
  `int64`. `scmd.data.dataset.collate` stores ids as `int32` — the right size for a 192,836 × 64 × 80
  array — and `F.cross_entropy` has no integer kernel below 64 bits. Embedding lookups accept
  `int32`, so the **forward pass runs and only the loss dies**. The whole M5 suite was green against
  a dtype the real corpus never produces, and it surfaced at step 1 of a 7.6-hour run. `torch_collate`
  now promotes; the rule is that where a module has a synthetic and a real source, one test must
  cross the seam with the real one.
- **`distractors._take` walked the whole 100,853-name premise universe per example** to remove a
  mean of 3.6 banned names — its own docstring said so. 42.68 ms per 16-example micro-batch against
  a 16.87 ms budget, projecting `epochs_per_day` 45.2 against a floor of 54.0: the smoke would have
  landed RED after 22.8 h. GAP-M5-011 prescribed a prefetcher; **profiling instead showed 85% of the
  cost in one line**, and `_EligibleView` (an O(|banned|) sequence `random.sample` consumes
  identically) took it to 2.63 ms — 16.2×, and now *below* that gap's own "is a prefetcher worth
  building" line, so its rule fires the other way.
- **`decls.txt` has 9 duplicate declaration names** over corpus_v2's 192,836 rows, and
  `write_splits` partitions `set(decls)` — so name → row is one-to-many and **`{name: index}` is
  always wrong here**. Each split's `n_train` in `splits.json` is exactly 9 below its row count,
  which is the mechanism confirming itself. `scmd.data.splits.split_indices` scans positionally.
- **R4's hold-out is the THREE-WAY INTERSECTION — 168,807 rows, 12.46%, not the ~5% one split
  suggests.** `[S17]` scores one checkpoint on `file`, `temporal` and `novel_premises`, so a row is
  trainable only if it is train-side in all three. And the corpus shrinking **raises**
  `epochs_per_day` ~14%: 63.57 re-derives to **72.62 against a band ceiling of 73.11**, so the pin
  must move in the same commit as the split or the row goes RED for the corpus getting smaller.
- **A per-step ratio of a rare class is noise.** `ptr_frac_gold` is ~0.6%, so one step carries ~6
  gold pointer tokens among ~38,000 scored positions. Reading `ptr_frac_pred` off a single step row
  gave 0.51× and looked like R9 drifting toward its 0.2 floor; the bucketed series the gate actually
  reads (~82 steps) says **0.774, rising monotonically from 0.596 and plateauing**. Read
  `series_pack`, never a step row, for any rate over a rare class.
- **A defensive `getattr(obj, "attr", None)` guard that SKIPS is indistinguishable from one that
  succeeded.** `EvalHarness._draw` set the protocol's temperature only on a sampler with a `.cfg`;
  `ArSampler` keeps `self.temperature`, default 0.0, so §9's matched AR arm drew *n* identical greedy
  proofs and reported them as *n* samples — the exact failure `EvalProtocol.__post_init__` refuses at
  configuration, through the one door that check does not cover. A sampler the protocol cannot reach
  is now REFUSED rather than drawn from.

**S15 is GREEN and `[S15]`'s fired `do_not_proceed_if` is
RESOLVED (2026-08-03)**: SIX mechanisms are repaired, the gold oracle reads 1.000000
over the regenerated fixture beside `tok.repl_clean_canonical_frac`, `eval.verify_per_s` is
measured against a real 16-worker pool, and WR-58 is CLOSED (standing 59 · 54 closed · 5
open). **P8 may start** — read `plan/P8-gate/`'s four documents first.

**The staged plan lives at `plan/plan.md`** — ten phases along the module dependency DAG, each with
an objective, its order, its dependencies, and four support documents (`objective.md`,
`caveats.md`, `gates.md`, `grounding.md`) so that whoever executes a stage does not rediscover what
an earlier one paid for. **If you are executing a stage, read `plan/plan.md`'s row for your phase,
that phase's four documents, and `SCOREBOARD.md` — then start.** `plan/plan.md` also carries the
authority table: which file wins when a document and a measurement disagree (short version:
`gates.toml` for thresholds, `SCOREBOARD.md` for status, `reports/*.json` for `[m]` figures,
`reports/gaps/*.json` for gap state — never the prose).

The single-document predecessor is kept unmodified at
`~/.claude/plans/read-the-whitepaper-design-warm-micali.md` (19 stages, S0…S18). It is what the
first six editions of `WORK_REVIEW.md` audited against, so rewriting it would invalidate those
findings; where the two disagree, **`plan/` is current** and the divergence is recorded rather than
silently resolved.

**`WORK_REVIEW.md` audits the built work against that plan.** **Tenth edition, 2026-08-04 15:30
UTC**, at `631452d` — the first to audit the adopted stack, **acted on the same day**. Standing:
**69 findings · 60 closed · 9 open · 0 in flight.** Nothing is filed BLOCKER, and `[S15]`'s clause is resolved. The adopted
stack's arithmetic all re-derives and the two-commit discipline held; what the edition found is that
**three of the six `impl_*` rows `786dba1` pre-registered are read by nothing and two of them were
never measured** — `impl_must_pass_s9_invariance` (WR-64: the committed invariance rows are
byte-identical to the pre-flip report, on a row whose 4.93e-7 headroom is smaller than the measured
1.276e-6 flex-vs-dense difference) and `impl_must_pass_s11_resume` (WR-65: `resume_bitwise`'s loop
script calls `build(tier)` on the CPU and `s11-gate` has no perf flag). WR-63 is the same shape a
third time: `make s9-measure` passes neither flag, so the documented re-derivation of the four
re-pinned rows returns 341.9 ms against a committed 226.1, and their `[m]` source strings never name
the configuration. WR-66: `[S16]`'s *"the commit that runs them is the commit that tightens this
row"* fired — micro-16 measured 10.485 GB — and the row, the ledger state and two plan documents did
not move. WR-67 (the re-pin reached `gates.toml` and this file and stopped) and WR-68 are **CLOSED** by the
propagation pass of 2026-08-04: §5.4 gains a third table, eight plan documents follow, both
`do_not_proceed_if` strings and `[S17]`'s seed-pair cost are re-priced, and the PRE-REGISTRATION
CHANGES table gains rows 11–13. WR-69 opened as the durable half — nothing checks plan prose against
`gates.toml` thresholds. WR-55 closed; WR-51 narrowed. **The ninth edition's paragraph follows, kept because its reasoning
still reads.** **Ninth edition, 2026-08-03 07:20
UTC** — the first to audit the S9/S11/S12/S15 emissions, at `d273b3d`. Standing:
**59 findings · 49 closed · 10 open · 0 in flight.** Nothing is filed BLOCKER, but **`[S15]`'s
`do_not_proceed_if` has fired** and P8 is stopped on it. All seventeen committed reports re-derive
(`EXIT=0`, one expected warning — the S7b stale gate), and **no threshold moved at all** in the 11
commits since the eighth edition, under a fired stop clause: `git diff eee5a03..HEAD --
config/gates.toml` is empty.

**WR-58 is CLOSED (2026-08-03) — the three mechanisms are repaired, both rows re-measured together at 1.000000, and the identity is enforced in `scoreboard.py verify`. The paragraph below is its history, kept because the mechanism story still teaches — and it was never a criticism of S15.** S15
measured its own stop clause honestly and stopped. What no document connects is that its three
failing targets are **GAP-M4-001's three named residuals, one for one** — `IsNonarchimedean.apply_sum_le`
(the tactic keyword `induction` suffix-matching the dep `Finset.induction`),
`CategoryTheory.PreGaloisCategory.exists_lift_of_mono` (`CategoryTheory.Sigma.desc`, a resolved full
name that will not parse back inside its own namespace) and
`Profinite.NobelingProof.GoodProducts.linearIndependentAux` (stage-1 conservatism citing
`Profinite.NobelingProof.e`). They are rows of the **same 200-target fixture** S3's oracle scores
1.000 on, and `eval.gold_oracle_pass1 = 0.985` is the identical 197/200 that S7b measured as
`tok.repl_clean_canonical_frac` and the S5 report committed as a **report-only `pass`**. So P8 is
blocked on an M4/M1 pass whose fix `references/SOLUTIONS.md` already surveyed — the offsets-emitting
pass behind `term_spans`; `ident_atoms` is at `scmd/lean/deps.py:581` — **not on an unknown and not
on the corpus**. Two claims in GAP-M7-001's prose are refuted by files already in the repo: the
populations are identical, and failure 3 is the harness artifact GAP-M4-001 diagnosed rather than a
corpus defect.

**Unblocking pass, 2026-08-03 — read this before the ninth edition's list below.** WR-53, WR-54 and
WR-59 are **CLOSED** and standing is **59 findings · 52 closed · 7 open**. `[S16]` and `[S18]` are
re-pinned against P4 in `[S9]`'s DEVIATION shape (**42.0 ± 15% / 24.141**, **16.2 ± 10% / 14.863**),
with six `_p4` companion rows in `schemas.py` so no `[m]` figure moved. **The collision to
internalise: "2.39 days / 41.9 epochs/day" was main-150M's at `Lp = 32` and is pilot-40M's at 80** —
main is **6.19 days / 16.2**, measured at micro-batch **8** because 16 OOMs, so
`configs/main150m.toml` needs 8 × 8. **WR-58 is narrowed and its own mechanism reading is corrected
on two of three**: S15's three failing gold proofs are three *different* mechanisms in two modules —
a tactic keyword M4 already has the token set for (1 of 602 occurrences), a **misresolution** caused
by resolving against an `import Mathlib` dump while verifying in the file's closure, and a `TermInfo`
range covering one character *inside* an identifier (**not** stage-1 conservatism). The
offsets-emitting pass closes only the first, so `references/SOLUTIONS.md`'s row is corrected. Two new
KB notes — `syntax-and-parsing` and `library-structure`, both previously listed as named gaps — and
two new probes, 49 green live. S8b's two REDs now carry pre-registered rules (`[S8b]` §1b: the
`k_freq` closed form, and `sibling_scope_ladder`) plus a §7.1 amendment naming the tier's two
incompatible definitions. **Nothing was widened and no `[m]` was altered; the two gap ledgers are
untouched because their reports are coupled to them by test and re-emitting needs a REPL host.**

**Six more stand from the ninth edition.** **WR-53** was the one to move before S16 —
`[S16].epochs_per_day = 111.8 ± 15%` gating the 20-epoch smoke run against P4's measured **41.9**;
it is now closed. Its context, kept because the reasoning still reads:
`plan/P8-gate/{gates,objective,caveats}.md` ordered that re-pin three times before P4 ran; §5.4's
stale *main* row reads "2.39 days / 41.9 epochs/day", which are now the **pilot's** numbers. Then:
S10 and S13 still have no `SCOREBOARD.md` row (**WR-57**); the `dev` column counts DEVIATION *lines*
so `[S9]` reads 2 for one block (**WR-59**); `pilot_peak_vram_gb_max = 24.141` is called "a bound
the card cannot reach" when node1's card is 25.281 GB under the row's own unit (**WR-54**); a P4
entry criterion in two plan documents was never executed (**WR-55** — the audit ran the half that
could bite: `corpus_v2` has **0 `<unk>` in 21,240,825 tokens**); WR-46's guard reads one measurement
artifact (**WR-56**); and WR-48, WR-50, WR-51 are unchanged.

**What came through clean.** S9's structural claim is intact with four orders of margin
(`perm_rel_err_fp64` 2.48e-14 against 1e-12), `k_axis_params = 0`, `ar_arm_params_match = True`, and
its one RED row is `xfail(strict=True)` with its gap id. S11 and S12 are green from node1 with
`gpu24` executed — bitwise resume across a process, MFU 0.366032 from a real step. And the bar was
not moved when moving it would have unblocked the project.

**One warning aimed at P4 was checked first and does not land.** The Tier G note says the encoder
*"must not be built as a 5,248-token sequence with a boolean mask … check this before model size if
the re-pinned ms/step comes back large"*, and it did come back large. But `scmd/model/encoder.py`
is already the `(B·K, Lp)` reshape the note recommends, and the mask that remains is a broadcast
key-padding mask, not the itemized document mask `dong2024flexattention`'s 5.49–8.00× is scoped to.
Measured at SCMD's real cross-attention shape: **1.42× on the operator in bf16, 1.00× on peak
memory**. The 341.9 ms and 21.95 GB are properties of the geometry.

**The audit's own contribution is the section "Two reds, one decision surface", and P4's entry
should read it before choosing.** `k_freq_maxdev` has a **closed form** — `E[maxdev] =
P(|gold| > 8)/4` — which predicts corpus_v2's measured 0.012705 to within 0.000092 and its 3,006
raises to 0.7%; the current 0.0041 would need `P(|gold|>8) < 0.0164` against a measured 0.050452, so
it was never satisfiable and S8's pass was the pre-join tail, not the gate working. And the sibling
shortfall is **coupled to S7c**: `sibling` has near-gold slot resolvability (0.9974 witness / 0.9778
type, because a same-file premise is in the target's import closure by construction), so
redistributing its shortfall to `retrieval_hard` costs another **6.39×** in per-example usability —
which makes widening `sibling` to the *import neighbourhood* the one repair that helps both tracks.
`references/notes/karpukhin2020dpr.md` maps the tier to DPR's *gold-of-other-queries*, which is
unbounded in K; `whitepaper.md:810` defines it as *same file / same namespace*, which is O(1) in K.
**A mixture specified as a fraction of K is only satisfiable by pools that scale with K** — that is
GAP-M2-012's root, and it is a §7.1 specification question, not a fact about mathlib.

**S14's headline re-derived independently in that audit** (638 triples, 0 mismatches; all six
decoding orders exact including τ-b).
The fifth edition shipped in `737ce03` still marking WR-27/28 `IN FLIGHT` after its own parent had
closed them, which is why a re-audit precedes any stage claim.

**WR-37 is CLOSED in full, and the window it held open was used rather than lost.** `[S7b]` and
`[S7b.thresholds]` landed in `13fc7ce`, before `hypo-bank` reported anything on node1 —
`hyp_standalone_frac_min`/`hyp_joint_frac_min` at 0.99, `hyp_unparseable_max = 0`, two report-only
keys, and a `do_not_proceed_if` gating the DEFEQ failure a parse-only check cannot see. All five
then PASSED at `8890d99`, and the block's own comment has been corrected in the direction WR-37
pointed: 0.99 was committed at `4d3c289` and `scmd/lean/hypo.py` first appears at `ff65c29` —
**the bar predates the instrument**, and the probe corroborated a committed number rather than
motivating it. **The paraphrase half is pre-registered too** (`wr/gates-reconciliation`, merged
2026-08-01): `paraphrase_equiv_proved_frac = 1.0`, `paraphrase_planted_negative_rejected`,
per-operator yield and per-example report-only, `mixture_endpoint = [0.10, 0.25, 0.65]`,
`name_collision_max = 0` — then extended the same day with the design review's clauses
(`paraphrase_label_valid_frac = 1.0` gated over emitted examples; pre-repair rate,
citation-weighted certificate coverage bounding `p`, closing-tactic split and emitted operator
mix report-only; the 2,253-certified / 5,814-candidate supply basis and the randomiser's
unit-test legality rules in the comments) — all committed while `paraphrase.py` still does not
exist, which is pre-registration in the full sense WR-11 established. **WR-38 is CLOSED** by the cheaper honest
option — `test_every_stop_condition_names_a_live_instrument`, so a `do_not_proceed_if` clause
naming no live instrument is now a red test; full clause evaluation remains the stronger future
option. **WR-44 is CLOSED**: `nearmiss_refuted_frac_report_only` is removed as row 10 of
`gates.toml`'s pre-registration table, and `[S7]`'s four-sided clause is restated against the
tiers that exist — the S7 stale-gate warning above is that removal waiting for node1's re-emit.

**WR-40 and WR-35 are closed (2026-08-01).** The S7 report no longer contradicts itself on BM25:
GAP-M2-002's ledger summary is re-derived from the shipped grid and propagated into the committed
report, and the BM25 paragraph below carries the committed figures with their parameterisation.
The durable half is `tests/unit/test_reports_gap_prose.py` — gap prose that restates a `k1` series
or a recall claim is checked against the measurement rows it sits beside, so the next half-updated
series is a red test rather than a paragraph a later reader must be warned about. The rest were
record-level and are closed — WR-22, WR-24…WR-26, WR-29…WR-32, WR-36, WR-42, WR-43 — including
**WR-31, closed 2026-08-02** (`bde7564`/`e0988db`): its ledger half landed as committed evidence
once `bbfd88f` marked inherited pre-contract runs historical and `539a3a3` fixed the emit
ordering. Read WORK_REVIEW before claiming a
stage, close findings in the commit that carries the evidence, and re-audit with the
**`stage-audit`** skill (`.claude/skills/stage-audit/`), which re-runs every `Verify` command and
checks each `Close by` clause was really satisfied rather than merely claimed.

**S7 is committed RED (`3698361`) and S8 committed green (`eb55806`). Both are done; the tier S7
built has since been WITHDRAWN by design.** S7 is red on one gate — `nearmiss.per_example` 1.776
against a pre-registered 3.0 — and that gate measures a construction the project no longer builds.

**Next action (reorganised 2026-08-02, `plan/plan.md`): pretraining first, on two tracks.** S7c
measured the slot-scope question GAP-M2-008's sample could not ask (it carried no distractor
slots): a distractor premise is usually not nameable in the target's **header env**, where the
bank renders in root `import Mathlib` scope — per-example usability of an unfiltered K=64 draw is
**2.4e-13** minted / **7.9e-10** hypothesis, and the in-closure filtered draw fails the
pre-registered 0.99 bar on **BOTH** substrates (minted_full 0.947006, hypothesis_full 0.952118,
`[m]` node1, `tests/fixtures/slot_closure.json`). Every decision that keeps failing gates
*verification*, not *pretraining* — so the plan is re-cut. **Track A** (Lean-free critical path):
**S8b — the pretraining corpus freeze — is BUILT** (3-tier schema major bump, randomised slot
names, the position-impossible dep filter, which drops **1,095** blocks over the corpus_v2 build's
own 196,929 parsed — 958 self-citing + **137** citing an own-module premise declared at or below the
target (S7c measured the second at **135** over its 134,184 eligible targets; two populations, and
only this line ever paired S7c's name with the corpus's number — WR-48), the
GAP-M2-001 bank join decided by its `under_lp` gate; slot text stays SOURCE, draws stay
unfiltered). `corpus_v2` is **192,836 examples** at `Lp = 80`, `corpus_id 9831f3a0501bc66a`.
**P4, P5 and P6 are now DONE (2026-08-03)** — S9 `5e8ff0e1f2342d8b`, S10 `76cc4ac9e416d7a0`,
S11 `21ed65b768263c8a`, S12 `252767dd994af569`, S13 `9344630aac701f19`; WR-57 closed with all
nineteen stages on the board. **Next on Track A is the multi-day pilot-40M + matched-AR pair
itself.** Its hardware blocker is **withdrawn**: the 2026-08-03 death was the maintainer's own
tinkering, not an unexplained fault, so no memtest gate stands (stated 2026-08-03; this paragraph
contradicted the one above it until 2026-08-04). **All computation runs on node1** — the laptop
reboots thermally under a sustained suite and loses the run silently. **Track B**, concurrent
with the GPU runs (CPU/REPL — S12's core split was designed for the coexistence): the maintainer's
**scope** decision, then the substrate fork, then `paraphrase.py`/the finetuning corpus and P7's
substrate layer — **S14 is already green** and needed none of it. **R4 does not wait on the fork**:
the kill-gate comparison verifies emitted proofs in each target's true prefix environment via S3's
verifier (gold oracle 1.000), pointers decoded to real names. The fork gates the finetuning corpus
and the deployment-realism arm (R12/R15), not the project.

**Track B's first item is still the maintainer's substrate decision — now scope-first, and no
longer blocking pretraining. GAP-M2-008 is MEASURED (2026-08-02) and its pre-registered fork
clause FIRED.** Gold proofs re-elaborated hypothesis-style in the S3-oracle
scope (where the same proofs score 1.000): **0.0721** on a 1,500-target stratified sample
(107/1,485; fixture shakeout 0.0496) against `hyp_gold_elab_frac_min = 0.95`, with the gated
substrate class alone — universe rigidity — at **0.6633** against 0.01, both committed at
`b9cdea8` before the harness existed. The rigidity is total for instantiation, not a two-universe
corner: a slot universe is a rigid parameter distinct from every target universe and every
concrete level, and the shared-universes diagnostic (printed names kept) recovers **nothing** —
107/1,485 identical, zero verdict flips — so no naming assembly helps. Two more mechanisms
measured: a DEF premise bound as a hypothesis is an opaque variable, not the def (112/1,378
failures); and the bank's root-scope rendering guarantee does not transfer to the header env
(out-of-closure notation fails to parse). The control arm (real names, proof unmodified, 215
targets) fails the same way at 85% universe-class, exonerating the harness (its own class:
0.0155). The full 134k pass was deliberately not run — the protocol conditions it on a clean
sample. `paraphrase.py` stays unwritten until the substrate is re-decided; substitute-back does
not face the rigidity (a global constant instantiates freshly per use) but forfeits `paraphrase`
(R12) — a fork, not a fix. Ledger: `reports/gaps/S7b.json` (GAP-M2-008, `open-measured-at-S7b`);
artifacts: `$data_root/data/goldhyp_v1/` on node1.

**Every `BASE` slot must carry a TRUE statement, and slot names are randomised (decided
2026-08-01).** The `near-miss` tier — mutating a real premise into a **false** one — was built,
measured (128,911 verified mutants over 45,300 premises, 69.7 REPL-hours, 0 chunks failed) and
withdrawn. Three reasons, ascending: the deployment distribution has no false premises, so a false
distractor trains the shortcut "reject the one that looks wrong" that deployment never offers; a
false statement has no slot semantics, because the non-theorems in real Lean practice (`by_contra`,
`suffices`, a `sorry`-backed conjecture) always arrive in a *structural role*; and under a
hypothesis-style substrate a false premise lets a model derive `False`, close any goal, and score on
verified pass@1 without selecting anything — which corrupts **R4 itself**. `wu2025alchemy` was the
warning read backwards: it runs the same mutation and keeps the ones that **remain provable**.

`paraphrase` replaces it — the gold premise restated in a provably-equivalent form and presented
*instead of* it. Not a distractor: one slot, one right answer, deliberately, because pretraining
assumes a unique preferred solution and accept-either belongs to a later Lean-reward finetuning
step. The check is S7's side 3 **inverted**, and S7 already measured the supply: 2,253 pairs proved
equivalent outright plus 5,814 that survived only because `arg_swap` exchanged the operands of a
*symmetric* relation and `a = b ↔ b = a` needs `eq_comm`, not a default simp lemma.

Names become randomised Lean-conventional ones: statement names must not be memorisable, only
*tactic* names are. This **turns §9's `opaque_names` ablation into the default** and inverts the
informative arm to *real* names — R1 stops being a risk to measure and becomes one the data cannot
express. `render_proof(ids, base_names, …)` already takes the name list as a parameter.

**The substrate is HYPOTHESIS-STYLE** (`theorem τ (p₁ : β₁) … : … := π`), decided 2026-08-01 on
the principle *"I favor sound solutions"*: it is the only substrate under which `paraphrase` is
sound, because the premise the verifier sees IS the one the model was shown. Substitute-back was
rejected — minimal and M1-preserving, but the slot text and the substituted lemma differ
syntactically and `rw` cares about form. It is C1 stated literally.

**Two of the three properties it was chosen for do not survive contact with Lean, and both are now
probed** (`references/lean/notes/hypothesis-style.md`). **It does NOT make admissibility
structural** — the earlier claim that it retires most of `verify.py` stage 1 is withdrawn. A
hypothesis-style proof can ignore every slot and cite the global constant, and the only complaint is
an unused-variable warning: the slot's type has to be *elaborated*, which needs `import Mathlib`,
which is the same scope that makes every mathlib lemma reachable by name. And **a hypothesis cannot
be universe-polymorphic**: a universe parameter is rigid inside its own declaration, so the same
premise used at two universes in one term is clean as a global constant and a type mismatch as a
binder. A target whose gold proof needs that cannot be written in hypothesis style at all. **The
rate is MEASURED (2026-08-02) and the fork clause FIRED** — see the Next-action block above:
gold re-elaboration 0.0721 on the stratified sample, universe class 0.6633 against the 0.01
bound, harness exonerated at 0.0155. The check has answered; the substrate decision is the
maintainer's.

**S7b's rendering sub-step is DONE and GAP-M2-006 is CLOSED** (`reports/S7b-M2-dataset.md`,
evidence `8f10a22088a17d8a`, green on all four tiers). `scmd/lean/hypo.py` renders every cited
premise as a binder type and proves it did, by elaborating `noncomputable example : β := @name` —
a **defeq** check, not a parse check, so a rendering that parses and means something else fails.
Over all 110,181 cited premises on node1: **0.992639** standalone, 0 chunks failed, 49.4 min at 20
workers. K premises from K different files in one scope: **50/50 at K=64**.

**The fix was not `pp.fullNames`, and that is the thing to remember.** Lean's pretty-printer
shortens names *against the open scope*, so a type re-printed in the **root scope** after
`import Mathlib` carries names that resolve in the root scope — the same scope that parses it back.
That alone moved standalone elaboration 0.450 → **0.807** at 70.4 tokens against 60.6, where
`pp.fullNames` on top of it changed the rate to 0.783, i.e. by nothing; the 106.4-token figure the
gap originally quoted was `pp.fullNames` **plus** `pp.universes`. The remaining ~19% is a five-rung
**ladder** — root; coercions and field notation written out; `pp.analyze`; `+ checkInstances`;
`pp.explicit` — every rung verified before acceptance. Realised mix: root **0.860**, fix 0.041,
analyze 0.051, analyzeI 0.024, explicit 0.024. Full detail in
`references/lean/notes/pretty-printing.md`: `ppExpr` prints for a reader, not for a parser.

**`Lp` is measured and the decision it forces is NOT taken.** Over all 109,370 renderings at ms16k:
mean **77.878** tokens, p90 114, and `premise_under_lp_frac_min = 0.90` is cleared first at
**Lp = 128** (0.9184 of the cited universe renderable *and* within `Lp`; 0.9600 citation-weighted).
The slot's **type alone** clears at **Lp = 112** — slot names are randomised, so charging `Lp` for
`CategoryTheory.Limits.FormalCoproduct.isLimitPullbackCone` measures a string the model never sees,
and the mathlib name costs 7.193 tokens mean. Against SOURCE over the same 100,107 names: 34.483 vs
78.499, so the substrate costs **2.28× per slot**, and the encoder is **128 + 64 × 128 = 8,320**
tokens/example against §5.4's 2,176. **Accept it, cut `K_MAX`, or move the coverage gate — that is a
§5.2 decision and this stage deliberately does not take it.** §5.4's throughput figures stay PENDING.

**GAP-M2-001 has its fix, and the join is now implemented (`27d5534`).** The pass its ledger asked
for — "one `import Mathlib` REPL pass for those 9,328 types" — rendered **9,263 of 9,328 = 0.9930**
with a type Lean confirmed rather than merely printed, and `scmd/data/build.py` now consults the
bank when a dependency has no `pp_type` in S2's records — routed through `render_premise(style=HYP)`,
**never** `_from_source`, which deletes a leading token and would mangle a rendered type. Streamed
against the real bank (no Lean): **34,836 of the 34,978 dropped blocks (0.99594) recover; 142
remain** — an upper bound, since the authoritative figure is the rebuild's `shard.n_examples`, and
the rebuild stays deliberately behind the `Lp`/§5.2 decision. The bank's sha256 folds into
`corpus_id` only when a bank is joined, so the committed `corpus_id 6776fcb5c8fd4521` still
re-derives bank-less.

**Three defects the gates caught that review did not**, each worth not rediscovering: a regex cannot
match balanced parens, so `Type (max (max u_2 u_3) u_1)` left three universes undeclared; `Sort`
matches inside `pqr.SortedLE` unless the sort former is required to be a whole identifier;
and `#check` puts universe levels **on the head** (`Cardinal.{u_1} : …`, no `@`), which made 47
ordinary constants look absent from the environment. The third is why `n_no_check` is **15**, not 49
— and 15 of 110,181 is `references/lean/OPEN.md`'s **L-2** answered: the environment does contain them.

**GAP-M2-008 is measured and is now the fork** (`open-measured-at-S7b`, still blocking S7b): the
substrate question it settles is above, in the Next-action block. The subsidiary questions it was
also carrying are answered along the way — `rw` does fire through a binder when universes permit
(the rw/motive class is 0.152, form-sensitivity rather than absence), instance resolution through
binders is a non-problem at these K (16/1,378), and the occurrence filter held (harness class
0.0155, none of it substitution into term positions). Ledger: `reports/gaps/S7b.json`.

**GAP-M2-004** (per_example 1.776), **GAP-M2-005** (realised mixture off by 0.2618) and
**GAP-M2-003** (mutant names 82.9% suffixed) are
`superseded-at-S7b` — not closed (nothing was repaired) and not dropped (they are the evidence the
redesign rests on). GAP-M2-003 is moot twice over — the tier is withdrawn AND every slot name is
randomised — but its surviving constraint is recorded in its supersession prose: the
randomised-name generator's suffix distribution must match the cited-premise population (7.35%
suffixed), or the suffix becomes the tell with the opposite sign. The 109 MB bank is kept for the
same reason, and its equivalent pairs are the
paraphrase tier's raw material. S8's label builder's inherited **GAP-M4-001** now has its filter
implemented (`03442e7`, below) — 197/200 re-measured on node1, open on three characterised
residuals rather than closed.

**What the 2026-08-01 literature pass left, after the redesign.** `xin2024deepseekprover`'s
*hypothesis rejection* (`… : False` from the slot's own binders) is **retained and pre-registered**:
no operator now weakens a binder, but a paraphrase with an inconsistent binder set is still a
degenerate fact in a slot, and it is the one guard that would catch a future operator reintroducing
the failure. `refuted_frac` is **withdrawn with the tier it served** — it turned "the battery did
not close it" into a certificate for a statement asserted to be FALSE, and no slot is now false.
The bank ran three-sided; the fourth side was pre-registered before any code for it existed and has
not been measured. The BM25 half is
already measured and therefore only ever a corroboration: MePo (`meng2009relevance`) scores `m/n`
and has no `k1` at all, which is both halves of GAP-M2-002 arriving from a 2009 ITP filter.
`qu2021rocketqa` adds the one thing neither measured — a top-scoring non-dependency is not a
non-premise, and the head of the ranking is where usable-but-uncited siblings concentrate, so the
false-negative rate wants sampling **per `k1`** before S16 re-decides the sweep against pass@1.

Four things S7 learned that later stages must not rediscover:

- **A mathlib source signature is not self-contained, and a near-miss bank cannot use
  `import Mathlib`.** Measured over 300 premises drawn uniformly and 300 by citation count, the
  UNMUTATED signature elaborates standalone **7.7% / 22.3%** of the time — `variable {α : Type*}
  [Monoid α]`, `open` and local notation live in the file above it. Against a bare import the accept
  rate was 6.8% and 120 of 133 rejections were `ill-formed` for reasons that had nothing to do with
  the mutation. In the premise's own `declaration_context` (S3's chain, cut at `char_end` so the
  premise is in scope for its own mutants) it is **52%**.
- **The tactic battery is bounded by the FILE's import closure, and an unknown tactic is a PARSE
  error `first` cannot catch.** `norm_num`, `tauto`, `aesop`, `positivity`, `linarith` and `ring`
  are unavailable in a small-closure file; `rfl assumption trivial omega decide simp simp_all
  exact?` are not. One absent member poisoned the whole battery for that file — 54 of 158 mutants
  came back `repl-error` at "line 7, column 8: unknown tactic", which is `norm_num`'s line.
- **`first | simp | exact?` never reaches `exact?`.** `first` commits to the first alternative that
  succeeds AS A TACTIC, and `simp` succeeds whenever it makes progress. Every alternative is
  `(tac; done)` and the block ends `| sorry`, which also turns "unproved" and "did not elaborate"
  into a count (errors, sorries) instead of a match on Lean's message text.
- **The mutant's NAME is a lever, and every naming rule closes a leak — but not the last one.**
  Renaming by the conclusion's relation gives a `weaken_hypothesis` mutant `le` in its name and `<`
  in its type, a mismatch present in no real mathlib lemma and so a free classifier for "this slot
  is the fake one"; an unbounded prime loop produces `Set.union_subset''''''''`. The rename is per
  operator and the fallback walks `DISAMBIGUATORS` (`'`, `''`, `₂`, `_aux`, `_left`, `_right`).
  **It ended 82.9% suffixed against mathlib's own 7.44% over the same 110,181 cited premises —
  GAP-M2-003, superseded at S7b: the tier is withdrawn and slot names are randomised, so the
  'variant of X' tell is unexpressible.** An 11× gap on one trailing character is a name classifier
  that reaches most of the tier without reading a type, and sampling could never fix a bank that is
  83% suffixed. What survives the redesign is the constraint, not the defect: the randomised-name
  generator's suffix distribution must match the cited-premise population (7.35% suffixed), or the
  suffix is the tell with the opposite sign.

**BM25's `k1`/`b` sweep has no interior optimum (GAP-M2-002).** Over the 100,853-premise universe
mean-rank-of-true-deps improves monotonically as term-frequency saturation is removed — 9,397 at
`k1=2`, 8,901 at 6, 8,783 at 10, **8,698 at 20** with `b=1` (`bm25.grid`, the committed re-measured
series) — because Lean has no stopwords, no
synonyms and no rhetorical repetition, so a repeated symbol is a repeated occurrence of the same
object and saturating it is wrong. Two things to carry forward: the head and the tail **disagree**
(recall@10 peaks at `k1=3.0` at 0.2609 and falls to 0.2356 at the selected `k1=20`, while mean rank
keeps improving), and the **gold↔hard gap is NEGATIVE** (gold 32.6674 against 54.4892 for the
top-16 hard negatives at the selected `k1=20, b=1`, over 1,920 targets — gap −21.8217). A negative
gap is the good direction for R2: the hard negatives are lexically closer to
the target than the gold premises are, so the tier is not filterable by lexical score. `k1`/`b`
should be re-decided at S16 against verified pass@1, which is the objective mean rank is a proxy for.

**`Lp` went 32 → 64 at S6 and 64 → 80 at S8b, and it is the most expensive correction in the
project.** A truncation budget cannot be sized from a mean. S6's curve, over the 100,853 distinct
premises any dep set cites, rendered as mathlib's own signature at ms16k **[m]**:

| `Lp` | 24 | **32** | 40 | 48 | 56 | **64** | 80 |
|---|---|---|---|---|---|---|---|
| distinct premises fitting | 0.400 | **0.611** | 0.755 | 0.844 | 0.896 | **0.928** | 0.962 |
| weighted by citation | 0.592 | 0.772 | 0.869 | 0.921 | 0.949 | 0.965 | 0.981 |

GAP-F2-001 estimated 0.668; it is 0.611, and the fallback `gates.toml` named (`Lp→40`) reaches
0.755. **S8b then re-measured on the MIXED population the corpus actually ships** — S2's SOURCE
records plus S7b's verified bank where S2 has none (GAP-M2-001's join), with the randomised slot
name charged at `NAME_LP = 8` rather than the mathlib name's 7.193-token mean. 110,116 of the
110,181 cited premises, ms16k **[m]**:

| `Lp` | 32 | 40 | 48 | 56 | **64** | **80** | 96 | 112 | 128 |
|---|---|---|---|---|---|---|---|---|---|
| distinct premises fitting | .512 | .687 | .794 | .858 | **.899** | **.944** | .964 | .976 | .983 |
| weighted by citation | .652 | .798 | .872 | .913 | .941 | .967 | .981 | .987 | .992 |

**64 gives 0.8994 against the 0.90 bar — a miss by 0.0006**, which is exactly the shape that invites
rounding. `[S8b]` pre-registered the *rule* (the smallest rung of `lp_ladder` clearing 0.90) before
the measurement, so the next rung is simply taken: **`Lp = 80`**. Nothing there was a judgement
call, which is the whole value of pre-registering a rule rather than a value. **Encoder length went
2,176 → 4,224 → 5,248 tokens/example**, so §5.4's ms/step, epochs/day, peak VRAM and the 2.39-day /
21.5-hour headlines were superseded and **were re-measured at P4** on node1 against `corpus_v2`
(2026-08-03): pilot 341.593 ms / 21.946 GB / 42.0 epochs/day at micro-32, main 221.848 ms /
13.512 GB / 16.2 at micro-**8**. §5.4 carries the new table beside the `Lp = 32` one, and `[S16]`
and `[S18]` were re-pinned with it (WR-53).

The pretraining corpus is at `$data_root/shards/corpus_v2` — **192,836 examples** (corpus_v1's
160,654 plus the bank join's recovery, less the position filter's 1,095), sufficiency 1.0, zero
leakage on all three splits, near-dup 0.002648, `novel_premises` 0.049998, `corpus_id
9831f3a0501bc66a`. Re-derivable with `make shards` (node1); **corpus_v1 is kept**, because S6's and
S8's committed reports were measured against it and `verify` re-derives them from the bytes on
disk.

**S14 is green (`1942c8a`) — the first P7 stage, and the only one whose figures are
host-independent.** `pass_at_k` is Codex's estimator transcribed from Figure 3, agreeing with
exhaustive enumeration at **1.0 over all 638 `(n,c,k)` with n ≤ 12** — the enumeration shares no
algebra with either implementation, which is what makes 1.0 evidence rather than one expression
compared to a rearrangement of itself. AFP and Kendall's τ come from `zhong2026parallelism`
**§5.1 Eq. (6)/(7)** and are exact on six hand-derived decoding orders. Two corrections landed
with it and are worth not re-making: **Codex says `n ≥ k`, not `n > k`**, and calls the `n = k`
value *unbiased* — SCMD refuses it on a **variance** argument of its own; and **AFP is Average
Finalization *Parallelism***, defined in §5.1, not the "average forward progress" of §3 that four
repo documents named (the phrase occurs 0 times in the paper). Eq. (7) is τ-a with **no tie
handling stated**, and parallel finalization guarantees ties, so τ-a deflates whenever AFP > 1;
τ-b is reported beside it and the choice is recorded rather than defaulted.

S4 and S5 are done and **GAP-TOK-001 is closed**. `scmd/tok/artifacts/{ms32k,ms16k}/tokenizer.json`
are committed beside a `CARD.json` recording the split, alphabet and holdout figures; `legacy/` is
the read-only exhibit. Every figure **[m]**, re-derivable with `make tok-holdout` (no Lean
toolchain), `make tok-roundtrip` and `make tok-align` (node1 — they read S2's `records.jsonl`), and
`make tok-repl` (a live REPL):

| | legacy | ms32k | ms16k |
|---|---|---|---|
| chars/token, 408-file holdout | **4.8094** | **4.0888** | **3.8206** |
| holdout files recovered | **0 / 408** | 408 / 408 | 408 / 408 |
| corpus texts recovered | — | **393,857 / 393,857** | **393,857 / 393,857** |
| `<unk>` | — | 0 | 0 |
| proofs above `Ly`=384 | — | 0.58% | 0.69% |

S5: span↔token alignment **0.9967**, separability **1.000000**, gold-label render **1.0** over
the 135,672 blocks that carry a premise, of 196,929 parsed, and 200/200 gold proofs still verify
after `decode(encode(p))`.

Six things S4/S5 learned that later stages must not rediscover:

- **A destructive pre-tokenizer cannot be fixed by adding a decoder.** `WhitespaceSplit` throws the
  separators away at ENCODE time. The layout has to become tokens: `↵<n>` for a newline plus its
  indent, Metaspace for the rest. Both markers occur 0 times in mathlib, and `LayoutCodec.check`
  raises rather than producing an ambiguous string.
- **Metaspace maps *any* whitespace to a space on decode** — a tab would round-trip to a space with
  nothing raised, GAP-TOK-001 one layer down. The codec accepts `' '` and `'\n'` only.
- **A leading space in the codec is worth 2.74% of the corpus's tokens.** Every statement and proof
  is a FRAGMENT starting at position 0, so without it each one pays the unmerged bare form of its
  first word. The 408-file holdout cannot see this — one file is one fragment — and HF's
  `prepend_scheme="always"` is not a fix: it adds conditionally and strips unconditionally.
- **`sorted(glob.glob(...))` is not `sorted(Path.rglob(...))`.** `'.'` sorts before `'/'` as a
  character and after it as a boundary, so the two orders differ from index 12 of mathlib. Same
  8,169 files, same 7,761/408 sizes, and **34 of 408 holdout files different** once the seed-0
  shuffle turns order into membership. `scmd.tok.split` is the one definition.
- **Masking granularity cost 3.40% of the token budget, deliberately.** A tactic ends immediately
  before `;`, `)` or `⟩` often enough that BPE merged the two and alignment was 0.9609. Nothing
  reaches the pre-registered 0.995 without isolating `)`; isolating it *everywhere* costs 5.00% and
  a pre-token-*final* one costs 3.40%. The whole ten-point frontier is in `[S4.thresholds]`. Note
  `span_separable_frac` was **1.000000 before and after** — no tactic ever shared a token with
  another tactic, so §6's masking was never at risk; the 3.40% buys boundary exactness, not
  correctness.
- **A pointer label cannot be made by substituting into a tokenisation.** `simp only [Set.mem_setOf]`
  tokenises as `▁[Set.mem` + `_setOf]`: the premise shares tokens with both brackets. Labels are
  built by cutting the codec string at the occurrence and encoding the pieces, which is also what
  makes the render exact by construction.

S3 is done. Its artifact is `$data_root/corpus/deps_v3/deps.jsonl` (one JSON line per module, every
theorem's resolved `deps`), re-derivable with `python -m scmd.lean.cli deps-summary` and no Lean
toolchain. Headline figures, all **[m]**: mean `|deps|` **2.5955** against §3.2's v1 7.785, K=64
coverage **0.99985**, zero-dependency **25.8%**, elaborator-confirmed **84.4%**, local hypotheses in
`deps` **0**, gold-proof oracle **1.000** over 200 targets. The corpus canonicalisation pass is at
`$data_root/corpus/canon_v1/canon.jsonl` — 10,846 attempts, yield **0.8649**, **23,663 premises made
explicit**, zero-dep 0.2918 → 0.0480 on that bucket, 13.9 min at 16 workers.

Four things S3 learned that later stages must not rediscover:

- **A dotted declaration NAME opens its own namespace.** `theorem Foo.b : True := a` resolves `a` to
  `Foo.a`; `theorem b2` does not. 16.2% of mathlib declarations write part of the namespace into the
  name, and reading the namespace as `full_name` minus `source_name` silently mis-resolves all of
  them. `namespace_of` is `full_name` minus its LAST component.
- **`Target.render` must preserve that prefix and the value separator.** Renaming to a bare
  `scmd_target` moves the proof out of its namespace; and the separator is not always `:=` — it is
  `=>` for equation-compiler alternatives and structure fields, `<|` for a piped value. `value_sep`
  carries it verbatim.
- **The cheap verifier stage may only reject what it can justify.** It has no `usedConstants`, so it
  must defer on an ambiguous name; and its lexer must skip comments and dot-notation on a term, or it
  rejects correct proofs for premises that exist only in prose.
- **`verified` is three conjuncts.** `closed ∧ admissible ∧ axioms_ok`. `native_decide` is clean,
  error-free and `sorry`-free, and only `#print axioms` sees it.
- **A declaration's context must be built as a CHAIN, never per target.** The contexts of one file's
  targets are nested, and the REPL retains every environment it creates whatever a cache does with
  its reference. Elaborating the full prefix per target took node1 from 90 GB available to 2 and had
  to be killed; elaborating one prefix per chunk and a small delta per target ran the same work in
  13.9 min with memory flat at 87 GB.

Four things S2 learned, kept because they still bind:

- **`infotree: "full"` is mandatory.** The cheaper `"original"` returns *zero* declarations: it filters
  out the `CommandInfo` declaration roots. There is no cheaper rung, so the "size ladder" question is
  closed. What works instead: never RETAIN a full infotree, a heavy-file admission gate
  (`HeavyGate`, 8 of 16 workers), size-scaled timeouts, and interleaved scheduling. Sixteen concurrent
  heavy files reached 71 GB of 94 and blew every budget; the shipped configuration holds ~36 GB.
- **`set_option … in` / `open … in` / `variable … in` NEST the declaration.** Reading only infotree
  roots lost 9,636 theorem headers — 5.2% — spread over 2,855 files so thinly that no per-file check
  saw it. `wrapped_decl` unwraps a level at a time, and the wrapper text is kept as `prefix_source`
  because a proof that only elaborates under `set_option maxHeartbeats 400000 in` will not verify
  without it. **S3's verifier must re-emit the prefix.**
- **`private` declarations are in the corpus** (2,736 of them), recovered via `privateToUserName?`.
  They are legitimate TARGETs and never premises — no other module can cite them — so §7's premise
  universe must filter on `is_private`.
- **177 files do not elaborate cleanly under the REPL** and 40 more have failing decl dumps. NOT
  heartbeat exhaustion — the lakefile sets no heartbeat option, and a 14-file sample contains zero.
  It sets `pp.unicode.fun`, `autoImplicit false` and `maxSynthPendingDepth 3`, and re-applying those
  fixes 6 of the 7 sampled files that had a real elaboration error; the other 7 of 14 fail only the
  decl dump. `env_cache.declaration_context` re-applies all three, so S3's verifier is unaffected.
  Instrumented 2026-08-01 (`tools/measure/nonelab_audit.py`, fixture
  `tests/fixtures/nonelab_audit.json`): the artifact partitions the population as 177 TOTAL (137
  elab-error, 39 dump-only, 1 neither), and a seed-0 re-draw measures 7 of 11 real errors cleared,
  2 of 14 dump-only, and 1 of 14 a bare-run heartbeat that itself clears under the options — the
  mechanism holds, the published fractions were draw-dependent. The 8.6% dot-on-local sibling in
  `verify.py` is superseded corpus-wide by `tools/measure/dot_on_local_rate.py`: **0.49%**.

§3.2's v1 corpus figures are a regex over source lines, not a count of declarations; §3.2 now carries
v2 tables beside them for both the corpus counts and `|deps|`, and `gates.toml` records every gate
that has moved, removals included. Measured pool throughput
on node1: 15.09× at 24 workers, ~0.74 GB marginal Pss per worker — CPU-bound, not RAM-bound.
`whitepaper.md` is v1.1 and is being amended to v1.2 as each stage measures a correction (v1.1 will
be preserved at `references/whitepaper.v1.1.orig.md`, as v1.0 already is). No `[m]` figure is ever
altered — new measurements are added as new rows with their own provenance.

Target hardware is `node1` (i9-14900K / 94 GB / 1× RTX 4090, nominally 24 GB and **25.281 GB as the
card reports it** in the decimal unit every VRAM row is measured in, 161 TFLOPS BF16 measured).
Two tiers, **re-measured at P4 on 2026-08-03 at `Lp = 80`** — the `Lp = 32` figures in parentheses
are what the plan was written against: **pilot-40M** (47.0M pinned / 47.216M measured, **2.38 days**
for 100 epochs at **42.0 epochs/day**, peak **21.946 GB** at micro-batch 32 — was 21.5 h at 111.8)
and **main-150M** (144.8M / 145.353M, **6.19 days** at **16.2 epochs/day**, 13.512 GB at micro-batch
**8** — was 2.39 days at 41.9). **Read the tier on any quoted headline: "2.39 days / 41.9
epochs/day" was main's at `Lp = 32` and is the pilot's at 80**, and main-150M no longer fits at
micro-batch 16 at all, so `configs/main150m.toml` **moved to 8 × 8** (WR-61, 2026-08-04 — it had
shipped 16 × 4, which OOMs, while three other documents said 8). §2.3's "VRAM — not binding" is
refuted at this geometry, and the two R4 arms cannot co-reside on one card.

**SUPERSEDED AGAIN ON 2026-08-04, and this is the row to quote now.** The adopted stack
(`torch.compile` + a cross-attention `BlockMask`, both ON in the two run configs) re-pins all four
throughput/VRAM rows a second time — **pilot 225.533 ms · 20.289 GB · 63.57 epochs/day · 1.57 days
for 100 epochs**, **main 161.995 ms · 12.609 GB · 22.13 epochs/day · 4.52 days**, each measured at
its own micro-batch. **R4's sequential pilot pair is 3.15 days, not 4.77.** The `Lp = 32` and
unoptimised-`Lp = 80` figures above are kept because they are the provenance of §5.4's and P4's
published tables and no `[m]` figure is ever edited — `schemas.MEASURED` now carries all three sets
(`*_adopted`, `*_p4`, original). Three stages disclose two DEVIATION blocks each, which is why
`SCOREBOARD.md`'s `dev` column reads 7 rather than 4.

### Where you are, and where node1 is

**You are almost certainly NOT on node1.** Development happens on the laptop `hyperlolipop`
(RTX 4090 *Laptop*, 16 GB VRAM, 45 GB RAM, no `/data`); node1 is remote and reachable as
`ssh node1`. Consequences worth internalising before running anything:

- The laptop **can** run the Lean tier — the pinned REPL is built at `0cc6026` and mathlib v4.31.0
  has all 8,176 oleans. It **cannot** carry a throughput, MFU or peak-VRAM claim: different GPU
  part, different power cap, torch 2.13.0+cu130 against node1's measured 2.10.0+cu128. Those live
  in the `gpu24` tier, which is node1-only — the stage gate refuses an attestation from a card
  under 23 GB. The `measure` tier is corpus-scale rather than GPU-bound and has run green on both
  hosts; since WR-30 closed (2026-08-01) a `measure` run attests host + sha256 of every
  `$data_root` artifact it read, so *where a figure came from* is checkable, not host-refused.
- `origin` is a **bare repo on node1** at `/data/git/LeanDLLM.git`. Both hosts commit. From node1
  that path is local, so a multi-day run records its own results with no network.
- Both hosts run **conda** environments, and node1's is `~/miniconda3/envs/scmd` (python 3.13.14,
  torch 2.10.0+cu128). It replaced a `--system-site-packages` venv on 2026-07-30, after a workstation
  update moved the system python 3.13 → 3.14 and removed 3.13: the venv's interpreter resolved to
  3.14, its `lib/python3.13` tree became unreachable, and the torch it had inherited from
  `~/.local/lib/python3.13` was left serving no interpreter at all. **A venv does not own its python;
  a conda env does**, and §2.2/§5.4's throughput figures are only comparable while the interpreter and
  the torch build stay pinned by the project rather than by apt. `PYTHONNOUSERSITE=1` is mandatory —
  a conda interpreter puts the user site *ahead* of its own site-packages, and the orphaned 3.13 tree
  is still there — so the `Makefile` exports it and `conda activate scmd` sets it.
- All generated data lives at `$data_root` (`/data/scmd` on node1), **outside the repo tree** — not
  a `.gitignore` entry but a path that cannot be committed at all.
- Nothing is hardcoded and nothing environmental comes from `__file__`: paths resolve through
  `config/hosts/<hostname>.toml`. An unknown host is a hard error, deliberately, because a fallback
  would silently point at the wrong mathlib. Run `make doctor` first when anything looks wrong.

### Repo map

| path | what |
|---|---|
| `scmd/common/` | paths, config, **frozen schemas**, rng, ids, logging. No heavy imports — `import scmd` must work on a bare interpreter. |
| `scmd/lean/` | **M1** — the only module that talks to Lean. Nothing else may spawn `lake`/`lean`/`repl`. |
| `scmd/tok/` | **M4** — artifacts, layout codec, encode/decode, pointer rendering, alignment. `pure.py` is a second implementation of encode/decode for node1 (no `tokenizers` there) and is parity-tested id-for-id against the HF path on every committed fixture. |
| `scmd/data/` | **M2** — shard schema, splits, distractors, per-epoch assembly, ablations. `splits.file` CALLS `scmd.tok.split.seed0_split` rather than reimplementing it, so "byte-identical" is true by construction. `ablate.DepsRemoved` requires `acknowledged=True`. `nearmiss.py` is the one M2 module that talks to Lean — it asks `scmd.lean.pool` for sessions and `scmd.lean.env_cache` for the context cut, but never spawns anything; the driver lives here rather than in `scmd/lean/corpus.py` because M1 importing M2 would be a cycle. |
| `scmd/model/` | **M3** — architecture, objectives, samplers, repair. Never imports `scmd.lean`. |
| `scmd/train/` | **M5** — loop, EMA, checkpoints, metric store, supervisor. |
| `scmd/eval/` | **M7** — pass@k, the five §9 ablations, the R4 gate. |
| `scmd/report/` | **M6** — dashboard; the same `render()` produces the live page and the committed report. |
| `config/gates.toml` | **pre-registered** required tiers and thresholds per stage. Moving one needs a commit that says why. |
| `reports/` | committed evidence: one `<stage>.json` + rendered `.md` per stage, plus `SCOREBOARD.md`. |

### Working rules that are enforced, not suggested

- **Tiers, not skips.** `SCMD_TIERS` selects; an unselected tier is *deselected at collection*, and
  a **selected** tier whose dependency is missing is a **session error**. A skipped Lean test is
  exactly the evidence a commit claims to carry, so it must never pass silently.
- **`status` is computed.** `green` needs every tier `gates.toml` declares to have executed, zero
  failures, zero XPASS, and every capability attestation to validate. `INCOMPLETE` is not a milder
  green. `tools/scoreboard.py verify` re-derives each report and runs in `pre-commit`.
- **Reports are generated, never written.** `make report STAGE=S1 MODULE=M1` runs the suite itself.
- **The `Host:` trailer is checked against `hostname`.** You cannot commit `Host: node1` from the
  laptop. Commit from the host that ran the tests.
- **`xfail(strict=True)` with a GAP id is the only way to record a known gap** — fixing it turns the
  suite red, which forces the report update.

### Known gaps

**No blocking gap is open.** GAP-TOK-001 — the shipped `lean_ws32k.json` had `decoder: null` and a
`WhitespaceSplit` pre-tokenizer, so `decode()` destroyed all whitespace, newlines and indentation —
**closed at S4**, evidence in `reports/S4-M4-tokenizer.md` and the ledger at `reports/gaps/S4.json`.
The legacy artifact stays vendored read-only and is pinned by a NEGATIVE test in both directions:
4.8094 chars/token and **0 of 408** holdout files recovered, so the defect stays measurable instead
of becoming a paragraph.

**GAP-M2-001 — the join LANDED at S8b (`fix-landed-at-S8b`).** 34,978 of 196,929 parsed blocks
(17.8%) were dropped because at least one resolved dependency had no declaration record in S2's
extraction — 9,328 of the 110,181 cited premises are environment names (auto-generated projections,
recursors, `to_additive` derivations) that a SOURCE extraction never produced a record for. S7b's
rendering pass produced 9,263 of those as defeq-verified binder types, and `build.py` now consults
the bank through `premise_rest(style=HYP)` — **never** `_from_source`, which deletes a leading token
and would mangle a rendered type. **corpus_v2 is 192,836 examples against corpus_v1's 160,654.**

**The join was decided by a rule, not by preference, and the rule cost 24% of the encoder.** The
mixed SOURCE/pp_type surface is longer, so `[S8b]` pre-registered `lp_ladder` and the arbiter
`premise_under_lp_frac_min = 0.90` on the mixed population *before* measuring: 0.8994 at `Lp = 64`,
0.9439 at 80. A miss by 0.0006 takes the next rung. The clause's other branch — refuse the join and
ship SOURCE-only at 64 — is reached only if NO rung clears, and choosing it after seeing that it
would keep the cheaper geometry is the move WR-20 refuses. **65 cited premises still have no usable
rendering in either source**, and the blocks citing them are still dropped, for exactly the reason
S6 dropped them.

**GAP-M2-002, opened at S7, report-only.** The BM25 `k1`/`b` sweep has no interior optimum: `b` is
capped at 1 by definition and the argmin sits there, and `k1` improves monotonically to the
no-saturation limit at every grid width tried. The shipped `k1=20` is the flattest point of a
plateau. Not a defect in the ranking — the shape is a fact about the corpus — but the head and the
tail of that ranking disagree, and `retrieval-hard` draws from the head. It stays report-only
because mean-rank-of-true-deps is what the plan pre-registered and is the only objective available
before a model exists; picking `recall@10` after seeing it disagree is the move WR-20 refuses.
Re-decide at S16 against verified pass@1. Ledger: `reports/gaps/S7.json`.

Five gaps remain, none blocking. **GAP-M4-001** is the one S8 must act on: `dep_occurrences` matches
a premise by TEXT, so it also matches an identifier that is not a term reference, and expanding a
case-alternative label to its full name breaks the proof — `| one =>` becomes `| Submonoid.one =>`
and Lean answers `Invalid alternative name`. Measured: `tok.repl_clean_canonical_frac` 196/200. The
string property is unaffected (`render_exact_frac` 1.0 over the 135,672 blocks that carry a
premise, of 196,929 parsed); the fix is a position-aware occurrence filter, which belongs to S6
because S6 builds the labels.
**Surveyed 2026-08-01: the filter already exists** (`references/SOLUTIONS.md` #2). `ident_atoms`
(`scmd/lean/deps.py`) selects on `kind == "TermInfo"` — a case-alternative label produces no
`TermInfo` node — while `dep_occurrences` (`scmd/tok/align.py`) calls the pure lexer `lean_atoms`
instead. It is a call-site change, not a search. The one real decision: `ident_atoms` needs an
infotree, and `DepResolution.as_dict()` emits no offsets, so either S3's pass re-runs emitting
per-atom rows or a new pass does. `used_constants` in `records.jsonl` is a usable weak signal
meanwhile — a case label is never in it.
**Implemented 2026-08-01 (`03442e7`, node1):** `dep_occurrences` now classifies each matched atom —
lexical case-alternative-label and `name :=` binding detection → `non_term`, counted, never
rewritten; `used_constants` wired where labels are built; `term_spans` left as the slot for the
future infotree-offsets pass. Re-measured live: `tok.repl_clean_canonical_frac` **197/200**, from
196/200 — the recovered failure is exactly the gap's named defect. Open, not closed
(`fix-implemented-at-S7b`): three residuals, each characterised in the ledger — a tactic-keyword
suffix match in `using`-position (same class, `term_spans` subsumes it), a resolved full name the
declaration's scope won't parse back, and a cheap-verifier stage-1 artifact. The committed S5
report deliberately keeps its pre-fix 196/200 until a host runs all four S5 tiers green.

The rest: **GAP-M1-002** and **GAP-M3-001** (both in `reports/S0-M0-harness.md`; M1-002's ledger
entry still reads `open` although `scmd/lean/tactics.py` implements the fix — the record was never
updated at S2, and the next audit should settle it), and **GAP-F2-001**, whose 66.8%-fit figure S4
invalidated by retraining the artifact it was measured on. S6 re-measures it.

### The three claims the project rests on

- **C1** — with `BASE` given and sufficient, proving becomes *selection and arrangement over a finite
  presented set*, the regime where discrete diffusion beats autoregression.
- **C2** — masked diffusion tolerates ~100 epochs of repeated data (R_D\* ≈ 513) where AR saturates far
  sooner, so the same 31.6M-token corpus supports a much larger diffusion model.
- **C3** — masked diffusion makes *localised*, verifier-guided proof repair native rather than bolted on.

### The gate

**R4 kills the project.** Do not start the **4.52-day** main run (was 6.19 before the adopted stack)
until pilot-40M beats a matched autoregressive baseline on verified pass@1. Everything else is
downstream of that. The pilot pair itself is **3.15 days**, sequential — the two arms cannot
co-reside on the card.

---

## GPU knowledge base

**`references/gpu/` is the place to look before spending a day making the run faster.** Twelve
notes, **23 findings**, three archived primary sources, all measured on node1's card and pinned to
it (AD102 · cc 8.9 · driver 610.43.02 · torch 2.10.0+cu128). Read `references/gpu/INDEX.md` first,
and `notes/optimizations.md` — **the register** — before touching any of it: every proposed speedup
is scored there on four axes, of which *three are not speed* (does it change the computed values,
does it break P5's bitwise resume, can it be applied to only one arm of R4).

Its failure mode is **transfer**, not staleness: a figure taken on the laptop's RTX 4090 *Laptop* is
a different part and is wrong here in a way that reads as right. Claims are pinned the same way the
Lean KB pins them — structural facts from `torch.cuda`, behavioural ones by a probe in
`tools/measure/gpu_probes.py` recorded in `tests/fixtures/gpu_probes/replies.json`, SCMD's own step
by `tools/measure/arch_bench.py`. **Neither tool is a gate**: `scmd/model/cli.py throughput` remains
the only pass that can satisfy a `required_measurement`.

Six things it found that must not be rediscovered:

- **ADOPTED 2026-08-04 and ON in `configs/{pilot40m,main150m}.toml`** (which `ar40m.toml` inherits;
  both keys are in `MATCHED_FIELDS`): `torch.compile` (default mode) **+** a FlexAttention
  `BlockMask` on the DECODER CROSS-ATTENTION. Measured as shipped through `scmd.model.cli
  throughput`, each tier at its own micro-batch **[m]**: pilot **341.906 → 225.533 ms** (1.516×,
  21.946 → 20.289 GB), main **221.956 → 161.995 ms** (1.370×, 13.512 → 12.609 GB). **R4's pilot pair
  4.77 → 3.15 days; main-150M 6.19 → 4.52.** They are OFF in `base.toml` on purpose — `smoke.toml`
  inherits it and is `device = "cpu"`, and flex refuses a non-CUDA device.
  Adopt the two **together** — flex is reached through Inductor and was never measured without
  compile. Not `max-autotune`: it buys 1.02× and picks kernels by compile-time benchmarking, a
  bitwise-resume hazard, and `COMPILE_MODES` excludes it in code.
  **Two of the adoption rule's six conditions are pre-registered and NOT YET TAKEN, and
  `[S9.thresholds]` says so rather than reading as satisfied** (WORK_REVIEW WR-63/64/65): the
  invariance suite and `train.resume_bitwise` have never been measured with the flags on, because
  `invariance_over_seeds` and `s11-gate`'s loop script both called `build(tier)` and carried no perf
  flag — the same gap that made `throughput()` unable to see `[perf]`, one and two modules along.
  **The instruments were built 2026-08-04**: both passes now take `--compile-model` /
  `--flex-cross-attention`, `make s9-measure` defaults to `PERF ?= --compile-model
  --flex-cross-attention` (WR-63, closed), and every throughput and resume row names the program it
  measured. **The measurements are still owed and are one `gpu24` command each.** Two things
  building them showed: the invariance figure **is not invariant to the switches** (6.668e-07 bare
  vs 4.584e-07 compiled at the `perm` tier — which is why byte-identical rows across the flip meant
  the suite ran on the old path), and **bitwise resume holds under `torch.compile`** (0 of 287
  tensors, CPU; the flex half needs CUDA). Run `make s9-measure` and `make s11-measure
  --compile-model --flex-cross-attention` on node1 before quoting those rows as discharged.
- **`[S16].peak_vram_gb_max` is 11.533, not 22.318 (2026-08-04).** GAP-M5-006's two `gpu24` tests ran
  and passed, micro-16 measured **10.485 GB / 115.806 ms**, and the tightening discharges an
  instruction `[S16]`'s block had carried in writing since before the number existed. The projection
  it replaces (12.595) was 1.20× high. `epochs_per_day` stays at 63.57 (micro-32) with the shipped
  micro-16 rate of 61.90 disclosed beside it — nothing pre-registered moving that one.
  `reports/gaps/S12.json` still reads `open-not-yet-under-test` and moves when S12 is re-emitted.
- **Two lessons from landing it, both now rules in `[S9.thresholds]`.** It landed **inert** one
  commit first, and that is what made its own figure readable: with the flags off the same pass
  returned 341.906 against a pin of 341.916, so the port provably changed nothing before anything
  turned it on. And **a measurement pass that cannot see a switch can never pin it** — `throughput()`
  takes a *model* and never read `[perf]`, so `make s9-measure` timed the unoptimised path whatever
  the config said; then, once compile freed 1.66 GB, its free micro-batch ladder reached 16 at the
  main tier where the config ships 8. Both are explicit now (`--compile-model`,
  `--flex-cross-attention`, `--batches`, per-tier defaults).
- **The expensive mask is the cross-attention one, and this KB said the opposite first.** Removing
  the *encoder* self-attention mask is worth **nothing** (0.964×) — the `(B·K, Lp)` reshape already
  deleted it — while removing the *cross-attention* mask is worth 1.294×, of which flex recovers
  1.252×. The old block-alignment arithmetic (`Lp = 80` does not divide 128) was about the mask that
  is not the expensive one.
- **FP8 is a 1.72× REGRESSION end-to-end** despite being a real 2.01× on a GEMM, and its
  characteristic divergence appears after ~200B tokens against SCMD's 108.6 B — so `[S16]`'s smoke
  run **cannot** clear it and a pass there is a null result. Check that a change's failure mode is
  reachable inside the test before trusting the test.
- **A training step does not thermally decay** (drift 0.9948 over 30 min), so R4's calendar needs no
  sustained haircut — this *reverses* the 4.9% the GEMM probe implied.
- **The largest unclaimed win is packing, at 1.866×**, because ~35% of every training FLOP is spent
  on `<pad>` (mean premise 34.483 tokens in an 80-token slot). Its one risk is unmeasured: `compile`
  is contributing 1.19× *because* every shape is static, and real `cu_seqlens` packing is not.
- **A benchmark sharing the card reads exactly like a thermal curve, and the power column is the
  tell** — more watts for less of your work means the watts are someone else's. This has now bitten
  twice: once on the thermal probe, and once on the whole A–D probe group, whose committed fixture
  was ~2.2× slow until the owed second draw caught it (finding 23). **Every ratio survived both
  times**, which is why the KB argues from ratios. `test_gpu_kb.py` now makes the idle attestation a
  checked property: a draw with no `foreign_compute_apps` key is un-attested by construction.

`references/gpu/OPEN.md` carries what it could not settle. `doc/gpu-efficiency-bench.md` is the
unrun two-stage kernel program (Stage A adopts function-preserving work under an fp32 1e-5
equivalence check; Stage B **prices** geometry and chooses nothing), and `doc/techreport/` is the
30-page design review whose §7–§8 hold 16 ranked proposals — **all of them the maintainer's, by
their own framing rule.**

## Lean knowledge base

**`references/lean/` is the place to look before rediscovering a Lean fact.** Every stage so far
learned Lean the hard way — S2's `infotree` flag, S3's dotted-namespace rule, S7's parse-time
`unknown tactic` — and all of it was one REPL command away. Read `references/lean/INDEX.md` first.

A claim there is pinned, not asserted: behavioural claims are **probes** (`scmd/lean/probes.py`,
22 of them) whose replies are recorded in `tests/fixtures/lean_probes/replies.json` and re-run live
in the `lean` tier, one test per claim; structural claims quote the pinned toolchain source at
`file:line`; anything measurable over mathlib gets a script under `tools/measure/`. Re-derive with
`make lean-probes` (~8 s, one session). **A failing probe is a fact about Lean having changed, not a
stale fixture** — read the diff, fix the note, then `make lean-probes-force`.

Five things it found that nothing in the repo recorded, each with its probe:

- **The default simp set is 97,393 lemmas** — 27% of the 358,640-name premise universe, reachable by
  one admissible token without occupying a `BASE` slot. `simp` is in `STRUCTURAL_TACTICS`.
- **A `simp` proof whose source names zero premises consumes 16 constants**, one of them an ordinary
  mathlib lemma (`add_zero`); the same theorem proved explicitly consumes 2. That is **R7**'s gap,
  measured — and the mechanism behind §3.1's 25.8% zero-dependency proofs.
- **Equation lemmas do not exist until something asks**, and asking *mutates the environment*. A
  whole-environment dump cannot see them, so GAP-M2-001's fourth-TSV-column fix inherits the problem
  with a smaller number and the same shape.
- **Generated declarations DO carry source positions**, pointing at the parent command — so
  GAP-M2-001 is "ask for a type", not "recover a lost position".
- **Cited names differ systematically from declared names** (7.35% suffixed vs 5.50%, 1.888
  underscores vs 1.378). **GAP-M2-003's target population is *cited*** — 7.35%, not 5.50% (the gap
  is superseded at S7b; the figure now binds the randomised-name generator instead).

`references/lean/OPEN.md` carries what it could not settle, including two that could change a
shipped behaviour: whether the `AUTOMATION`/`STRUCTURAL` split is consumed anywhere the
classification matters (eleven tactics are on the wrong side of `ambient.py`'s own stated
criterion), and whether the 9,328 typeless premises are even present in a fresh environment.

## Reference library

`references/` is the archived evidence for every external claim in the whitepaper — **45 entries, 43
archived PDFs**. Read `references/INDEX.md` first — it has the full table, a coverage-by-claim
matrix, and provenance.

| what | where |
|---|---|
| Full index + coverage matrix | `references/INDEX.md` |
| Per-paper notes (verbatim quotes, caveats) | `references/notes/<key>.md` |
| Archived PDFs | `references/pdf/<arxiv-id>.pdf` — 43 of 45 |
| BibTeX | `references/scmd.bib` |
| **Citation audit** | `references/DISCREPANCIES.md` |
| **Open problems → does anything solve them?** | `references/SOLUTIONS.md` |
| Pinned reference implementations (**not** dependencies) | `references/INDEX.md` — Tier D |
| Pre-correction whitepaper | `references/whitepaper.v1.0.orig.md` |

**Before searching for a library, read `references/SOLUTIONS.md`.** Four of the project's open
problems have no external solution because the work is already in-repo, and each row names the
`file:line` that does it. Consistency across `INDEX.md`, `scmd.bib`, the index below and the
whitepaper's Appendix B is asserted by `tests/unit/test_refs_library.py`, not by hand.

**The 2026-08-01 second pass changed two S7 answers, and neither is a library.** §7.1's *"the
`near-miss` tier has no precedent"* is true of the retrieval literature and false of the
theorem-proving one — `wu2025alchemy` mutates mathlib statements exactly as `nearmiss.py` does and
keeps the ones that stay **provable**, 110k→6M, which makes it the best evidence that side 3 is
load-bearing rather than defensive. `xin2024deepseekprover` supplies two checks worth adding:
`… : False` from the mutant's own binders (a dropped hypothesis can leave an inconsistent set that
is vacuously true and passes every existing side), and proving `¬M` to replace a battery timeout
with a certificate. And `qu2021rocketqa` names a failure of `retrieval-hard` the whitepaper did not
track: a top-scoring non-dependency is not a non-premise, which is harmless for sufficiency and
lands squarely on §9's premise precision and on how R2 is read.

### Index

Keyed as in `scmd.bib`. "Substantiates" points at the whitepaper section that needs it.

| key | paper | substantiates | local |
|---|---|---|---|
| `prabhudesai2025diffusion` | Diffusion Beats AR in Data-Constrained Settings (NeurIPS 2025) | **C2**, §2.3, §7.2 | [notes](references/notes/prabhudesai2025diffusion.md) · [pdf](references/pdf/2507.15857.pdf) |
| `ye2025beyond` | Beyond Autoregression / MGDM (ICLR 2025) | **C1** | [notes](references/notes/ye2025beyond.md) · [pdf](references/pdf/2410.14157.pdf) |
| `muennighoff2023scaling` | Scaling Data-Constrained LMs (NeurIPS 2023) | **C2** — origin of R_D\* | [notes](references/notes/muennighoff2023scaling.md) · [pdf](references/pdf/2305.16264.pdf) |
| `zhu2025premise` | Premise Selection for a Lean Hammer | §1.1, §9 — the 43.0% bar | [notes](references/notes/zhu2025premise.md) · [pdf](references/pdf/2506.07477.pdf) |
| `wang2026diffusionproof` | Diffusion-Proof | §1.1, **C3** | [notes](references/notes/wang2026diffusionproof.md) · [pdf](references/pdf/2606.19315.pdf) |
| `leang2026pythagoras` | Pythagoras-Prover | §6 tactic masking, §2.2, **R8** | [notes](references/notes/leang2026pythagoras.md) · [pdf](references/pdf/2606.12594.pdf) |
| `sahoo2024mdlm` | MDLM (NeurIPS 2024) | §6 forward process, `1/t` NELBO | [notes](references/notes/sahoo2024mdlm.md) · [pdf](references/pdf/2406.07524.pdf) |
| `first2023baldur` | Baldur (ESEC/FSE 2023) | §6 repair — **bounds C3** | [notes](references/notes/first2023baldur.md) · [pdf](references/pdf/2303.04910.pdf) |
| `du2026a3` | A3: AR Models Rival Diffusion at ANY-ORDER Generation | **challenges C1/C2 and R4** | [notes](references/notes/du2026a3.md) · [pdf](references/pdf/2601.13228.pdf) |
| `vinyals2015pointer` | Pointer Networks (NeurIPS 2015) | §5.3 pointer head | [notes](references/notes/vinyals2015pointer.md) · [pdf](references/pdf/1506.03134.pdf) |
| `zaheer2017deepsets` | Deep Sets (NeurIPS 2017) | §5.1 invariance | [notes](references/notes/zaheer2017deepsets.md) · [pdf](references/pdf/1703.06114.pdf) |
| `lee2019settransformer` | Set Transformer (ICML 2019) | §5.1 mechanism + cost | [notes](references/notes/lee2019settransformer.md) · [pdf](references/pdf/1810.00825.pdf) |
| `karpukhin2020dpr` | Dense Passage Retrieval (EMNLP 2020) | §7.1 distractor tiers | [notes](references/notes/karpukhin2020dpr.md) · [pdf](references/pdf/2004.04906.pdf) |
| `robertson2009bm25` | BM25 and Beyond (FnTIR 2009) | §7.1 `retrieval-hard` | [notes](references/notes/robertson2009bm25.md) · *no pdf* |
| `yang2023leandojo` | LeanDojo / ReProver (NeurIPS 2023) | §1.1, §7.3 `novel_premises` | [notes](references/notes/yang2023leandojo.md) · [pdf](references/pdf/2306.15626.pdf) |
| `xin2025realprover` | REAL-Prover | §1.1 premise-conditioned AR | [notes](references/notes/xin2025realprover.md) · [pdf](references/pdf/2505.20613.pdf) |
| `ren2025deepseekproverv2` | DeepSeek-Prover-V2 | §9 scale context | [notes](references/notes/ren2025deepseekproverv2.md) · [pdf](references/pdf/2504.21801.pdf) |
| `hoffmann2022chinchilla` | Chinchilla (NeurIPS 2022) | §2.3 every optimal N | [notes](references/notes/hoffmann2022chinchilla.md) · [pdf](references/pdf/2203.15556.pdf) |
| `chowdhery2022palm` | PaLM (JMLR 2023) | §2.2 MFU definition | [notes](references/notes/chowdhery2022palm.md) · [pdf](references/pdf/2204.02311.pdf) |
| `chen2021codex` | Codex | §9 pass@k estimator | [notes](references/notes/chen2021codex.md) · [pdf](references/pdf/2107.03374.pdf) |
| `zhong2026parallelism` | Parallelism & Generation Order in MDLMs | §9 AFP/τ, **R5** | [notes](references/notes/zhong2026parallelism.md) · [pdf](references/pdf/2601.15593.pdf) |
| `arriola2025blockdiffusion` | Block Diffusion / BD3-LM (ICLR 2025) | §6 length, **R6/R8** | [notes](references/notes/arriola2025blockdiffusion.md) · [pdf](references/pdf/2503.09573.pdf) |
| `nie2025llada` | LLaDA | §6 sampling, **R10** | [notes](references/notes/nie2025llada.md) · [pdf](references/pdf/2502.09992.pdf) |
| `wu2025fastdllm` | Fast-dLLM | §6 parallel decoding | [notes](references/notes/wu2025fastdllm.md) · [pdf](references/pdf/2505.22618.pdf) |
| `wu2025fastdllmv2` | Fast-dLLM v2 | §1.1, **R11** | [notes](references/notes/wu2025fastdllmv2.md) · [pdf](references/pdf/2509.26328.pdf) |
| `sun2023difusco` | DIFUSCO (NeurIPS 2023) | §5.3 subset-selection precedent | [notes](references/notes/sun2023difusco.md) · [pdf](references/pdf/2302.08224.pdf) |
| `kapur2024syntaxtrees` | Diffusion On Syntax Trees | scale-up: typed denoising | [notes](references/notes/kapur2024syntaxtrees.md) · [pdf](references/pdf/2405.20519.pdf) |
| `shao2026constrained` | Constrained Code Generation with Discrete Diffusion | scale-up: constraints in the loop | [notes](references/notes/shao2026constrained.md) · [pdf](references/pdf/2605.16829.pdf) |
| `wu2021int` | INT (ICLR 2021) | §11 P5 saturation generator | [notes](references/notes/wu2021int.md) · [pdf](references/pdf/2007.02924.pdf) |

**Tier C — added 2026-08-01 to close §10's uncited risk surface** (R1–R4, R6, R7 and R9 carried no
citation at all). Tiers are provenance-of-addition, not citation status: a Tier B or C entry the
whitepaper later cites stays where it is.

| key | paper | substantiates | local |
|---|---|---|---|
| `xue2025anyorder` | Any-Order GPT as Masked Diffusion Model | §9 matched baseline, **R4** — the AR/MDM comparison is architecturally confounded | [notes](references/notes/xue2025anyorder.md) · [pdf](references/pdf/2506.19935.pdf) |
| `yu2026revise` | Revise, Don't Freeze | §6 repair, **bounds C3** — *preservation bias* | [notes](references/notes/yu2026revise.md) · [pdf](references/pdf/2606.01026.pdf) |
| `wang2025remdm` | ReMDM: Remasking Discrete Diffusion Models | §6 remasking sampler, **C3** | [notes](references/notes/wang2025remdm.md) · [pdf](references/pdf/2503.00307.pdf) |
| `zhang2026reflective` | Multi-Turn Reflective Masking | **C3** — the local-edit mechanism | [notes](references/notes/zhang2026reflective.md) · [pdf](references/pdf/2606.16700.pdf) |
| `gong2025diffullama` | DiffuGPT / DiffuLLaMA (ICLR 2025) | **R11** — the general AR→diffusion result | [notes](references/notes/gong2025diffullama.md) · [pdf](references/pdf/2410.17891.pdf) |
| `kim2025flexmdm` | Any-Order Flexible Length Masked Diffusion | **R6** — variable length by insertion | [notes](references/notes/kim2025flexmdm.md) · [pdf](references/pdf/2509.01025.pdf) |
| `pannatier2024sigmagpt` | σ-GPTs | §9's optional any-order AR arm | [notes](references/notes/pannatier2024sigmagpt.md) · [pdf](references/pdf/2404.09562.pdf) |
| `see2017pointergen` | Pointer-Generator Networks (ACL 2017) | **R9** — the `p_gen` soft switch | [notes](references/notes/see2017pointergen.md) · [pdf](references/pdf/1704.04368.pdf) |
| `merity2017pointersentinel` | Pointer Sentinel Mixture Models (ICLR 2017) | **R9** — the sentinel gate | [notes](references/notes/merity2017pointersentinel.md) · [pdf](references/pdf/1609.07843.pdf) |
| `mikula2024magnushammer` | Magnushammer (ICLR 2024) | §7.1 dense retrieval tier | [notes](references/notes/mikula2024magnushammer.md) · [pdf](references/pdf/2303.04488.pdf) |

**Tier E — added 2026-08-01 (second pass) against the modules S7/S8 are writing**, not against the
gap ledger. Two of these change what S7 must measure; both amendments are marked **pending at S7**
in §7.1.

| key | paper | substantiates | local |
|---|---|---|---|
| `wu2025alchemy` | Alchemy: symbolic mutation of mathlib (ICLR 2025) | §7.1 `near-miss` — the same mutation, the **inverse** filter; §11 P5 | [notes](references/notes/wu2025alchemy.md) · [pdf](references/pdf/2410.15748.pdf) |
| `xin2024deepseekprover` | DeepSeek-Prover (V1) | §7.1 — hypothesis rejection and proving the negation | [notes](references/notes/xin2024deepseekprover.md) · [pdf](references/pdf/2405.14333.pdf) |
| `qu2021rocketqa` | RocketQA (NAACL 2021) | §7.1 `retrieval-hard` false negatives; **R2** | [notes](references/notes/qu2021rocketqa.md) · [pdf](references/pdf/2010.08191.pdf) |
| `meng2009relevance` | MePo — lightweight relevance filtering (JAL 2009) | §7.1 — the ITP precedent for lexical filtering, and a prior for `b` | [notes](references/notes/meng2009relevance.md) · *no pdf* |
| `chen2024premiseorder` | Premise Order Matters (ICML 2024) | §5.1 — the motivation for invariance; §9's shuffled arm | [notes](references/notes/chen2024premiseorder.md) · [pdf](references/pdf/2402.08939.pdf) |
| `mirzadeh2025gsmsymbolic` | GSM-Symbolic / GSM-NoOp (ICLR 2025) | §7.1's central assertion; **R2** scale | [notes](references/notes/mirzadeh2025gsmsymbolic.md) · [pdf](references/pdf/2410.05229.pdf) |

**Tier F — added 2026-08-02 at the S7b substrate fork**, when GAP-M2-008 fired: the foundational
grounding of the universe rigidity and the precedent trail for the **minted-globals** candidate.

| key | paper | substantiates | local |
|---|---|---|---|
| `carneiro2019leantt` | The Type Theory of Lean (CMU thesis) | §7.1 fork — "no universe binding operations"; §2.8's per-instantiation duplicate constants (metatheory, not a substrate) | [notes](references/notes/carneiro2019leantt.md) · *no pdf* |
| `clune2024duper` | Duper (ITP 2024) | §7.1 fork — per-use instantiation of named premises (its fallback; Skolems are internal clause symbols, never declarations) | [notes](references/notes/clune2024duper.md) · *no pdf* |
| `qian2025leanauto` | Lean-auto (CAV 2025) | §7.1 fork — monomorphisation/erasure, both unavailable as a substrate | [notes](references/notes/qian2025leanauto.md) · [pdf](references/pdf/2505.14929.pdf) |
| `blanchette2013enctypes` | Encoding Monomorphic and Polymorphic Types (LMCS 2016) | §7.1 fork — the taxonomy; "nonmodular" = the deployment constraint | [notes](references/notes/blanchette2013enctypes.md) · [pdf](references/pdf/1609.08916.pdf) |
| `wang2023legoprover` | LEGO-Prover (ICLR 2024) | §7.1 fork — premises reified as named file-scope globals, never binders | [notes](references/notes/wang2023legoprover.md) · [pdf](references/pdf/2310.00656.pdf) |


**Tier G — the P4/P5 build surface, added 2026-08-03 in three passes.** **198 entries** on
architecture, context length, diffusion-LM hyperparameters, pretraining design and the matched
AR-vs-diffusion comparison — the four surfaces P4/P5 must decide and the library had almost nothing
on. The first pass was 81 entries (822 fragments, 0 unreproducible after seven withdrawals,
`DISCREPANCIES.md`); the second added **64** against the questions the first left open, with **0
withdrawals**; the third added **54** (16 architecture, 13 context, 13 diffusion, 12 pretraining;
583 fragments, 0 unreproducible, 0 withdrawals) against the questions the second left numbered.
Per lane the tier is now G.1 47, G.2 47, G.3 43, G.4 45, G.5 16, and the library is **248**.
**Every note records the scale a recipe was validated at**; most of this literature is decoder-only
AR at ≥1B on single-pass data, and SCMD is none of those.

**Two of the third pass's entries are `NO_PDF`** — `huang2020tfixup` (PMLR only) and
`wang2021posbert` (ICLR 2021; every OpenReview endpoint now answers HTTP 403, and the note carries
the Wayback Machine command that recovers the PDF). A `NO_PDF` entry is outside
`test_refs_quotes.py`'s reach, so its quotes are checked once by hand and never again — the standing
cost of the row, and the reason there are only six in 248.

**Four things the second pass settled that P4 must not re-derive.** (1) **SCMD is too shallow, and
it is not a decoder-only artifact** — `raffel2020t5` Table 2 is +1.93 GLUE for depth at equal
parameters *under a denoising objective*, `tay2022scale`'s encoder-only-scaled `Small 32EL` (143M)
beats the 1.6× larger 223M `Base` downstream (AVG 79.81 vs 79.16) **on the worse pre-training loss
of the two** (Ppl(C4) −1.897 vs −1.752), and `turc2019wellread` reproduces it in bidirectional
masked LMs at pilot size. That perplexity inversion is independent corroboration of R4: selecting
SCMD's architecture on validation NELBO picks the wrong model. **The second pass wrote "the worst
pre-training perplexity in the table" and that is false** — Table 4's `Ppl (C4)` column is a log
likelihood, and `Small` (−2.021) and `Mini-8L` (−2.056) are both below 32EL. The inversion is
real; the superlative was not. Corrected 2026-08-03 by the third pass's review.

**And the depth claim has two dissents, not one.** Cramming's is explicable by its wall-clock cap.
`narang2021modifications`'s is not, and it is the closest setting in the lane — a 223M
encoder-decoder under span-corruption denoising, iso-parameter, **five seeds** — where depth 6→24L
spans **0.026 nats, non-monotone**, against 0.049 nats from a single activation change. Treat it as
the null hypothesis for any depth change, not as a footnote to (1). (2) **The encoder must not be built as a 5,248-token sequence with a boolean
mask** — live score density is 1.547%, the mask is 27.5 MB/example re-read every layer, and
`dong2024flexattention` measures 5.49–8.00× for a `BlockMask` over itemized-mask SDPA. Use a
`(B·K, Lp)` reshape; check this *before* model size if the re-pinned ms/step comes back large.
**The third pass corrected this to "reshape", not "reshape *or* `flex_attention`"** — and the
correction is arithmetic, re-derived 2026-08-03. `Lp = 80` does not divide FlexAttention's default
`BLOCK_SIZE = 128`, so no block aligns to a slot: a `BlockMask` computes 105 of 1,681 blocks and
recovers **16.01× of the 64.65× ideal, with 75.2% of the scores it does compute dead.** Dropping to
`BLOCK_SIZE = 32` recovers 48.03×, still short. The reshape gets the full 64.65× because the slot
boundary becomes a batch boundary. The 5.49–8.00× figure is also measured on alibi/sliding-window/
prefix-LM rather than a document mask, so it was never the right number for this shape. (3) **LayerNorm vs RMSNorm is settled** — five independent nulls, ModernBERT
choosing LayerNorm for kernel availability. (4) **`warmup = 2,000` and `β2 = 0.95` are internally
inconsistent by 50×**: `ma2021warmup`'s `2/(1−β2)` returns 40 at 0.95 and 2,000 at 0.999, so the two
values come from different recipes. Decide which, at P4, in the commit that re-pins
`[S9.thresholds]`.

**Tier G.1 — Architecture**

| key | paper | substantiates | local |
|---|---|---|---|
| `ainslie2023gqa` | GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints | whitepaper §5.2 (attention head design) and §5.4 (throughput) — it is an encoder-decoder study that… | [notes](references/notes/ainslie2023gqa.md) · [pdf](references/pdf/2305.13245.pdf) |
| `alayrac2022flamingo` | Flamingo: a Visual Language Model for Few-Shot Learning | whitepaper §5.1/§5.3 — cross-attention design: how to initialise the cross-attention pathway, and how often… | [notes](references/notes/alayrac2022flamingo.md) · [pdf](references/pdf/2204.14198.pdf) |
| `batley2026leviathan` | Leviathan: Decoupling Input and Output Representations in Language Models | whitepaper §5.3 ('output vocab head tied to the token embedding') — a controlled, scale-resolved measurement… | [notes](references/notes/batley2026leviathan.md) · [pdf](references/pdf/2601.22040.pdf) |
| `gu2025attentionsink` | When Attention Sink Emerges in Language Models: An Empirical View | whitepaper §5.2 (the attention softmax) and R5/R10 — a controlled study of attention sinks in ~60M LMs… | [notes](references/notes/gu2025attentionsink.md) · [pdf](references/pdf/2410.10781.pdf) |
| `henry2020qknorm` | Query-Key Normalization for Transformers | whitepaper §5.2 (attention) — the origin of QK-Norm, measured on 31M-48M encoder-decoders trained from… | [notes](references/notes/henry2020qknorm.md) · [pdf](references/pdf/2010.04245.pdf) |
| `kim2025perilin` | Peri-LN: Revisiting Normalization Layer in the Transformer Architecture | whitepaper §5.2 ('pre-norm LayerNorm') and R8 — normalisation placement, with 5 seeds per cell at… | [notes](references/notes/kim2025perilin.md) · [pdf](references/pdf/2502.02732.pdf) |
| `liu2024mobilellm` | MobileLLM: Optimizing Sub-billion Parameter Language Models for On-Device Use Cases | whitepaper §5.2 — the only large iso-parameter depth-vs-width sweep run at 125M and 350M, i.e. straddling… | [notes](references/notes/liu2024mobilellm.md) · [pdf](references/pdf/2402.14905.pdf) |
| `narang2021modifications` | Do Transformer Modifications Transfer Across Implementations and Applications? | whitepaper §5.1/§5.2 — the closest control experiment to SCMD's regime: a 223M encoder-decoder on a… | [notes](references/notes/narang2021modifications.md) · [pdf](references/pdf/2102.11972.pdf) |
| `rybakov2024stability` | Methods of Improving LLM Training Stability | whitepaper §5.2 (attention normalisation) and R9 — the only head-to-head ablation of seven logit-control… | [notes](references/notes/rybakov2024stability.md) · [pdf](references/pdf/2410.16682.pdf) |
| `shazeer2020glu` | GLU Variants Improve Transformer | whitepaper §5.2 (the MLP) and §5.4 (parameter accounting) — the origin of both the GEGLU result and the… | [notes](references/notes/shazeer2020glu.md) · [pdf](references/pdf/2002.05202.pdf) |
| `stollenwerk2026oec` | Output Embedding Centering for Stable LLM Pretraining | R9 (pointer/vocab logit competition) and §5.3/§8.1 — a 350-run controlled comparison of baseline vs logit… | [notes](references/notes/stollenwerk2026oec.md) · [pdf](references/pdf/2601.02031.pdf) |
| `wang2022deepnet` | DeepNet: Scaling Transformers to 1,000 Layers | whitepaper §5.2 (initialisation) — the only source found that derives separate encoder and decoder… | [notes](references/notes/wang2022deepnet.md) · [pdf](references/pdf/2203.00555.pdf) |
| `zhang2025redllm` | Encoder-Decoder or Decoder-Only? Revisiting Encoder-Decoder Large Language Model | whitepaper §5.1 (the encoder-decoder choice) and R4 (matched-baseline methodology) — the only modern… | [notes](references/notes/zhang2025redllm.md) · [pdf](references/pdf/2510.26622.pdf) |
| `zhao2026stilltransfer` | Most Transformer Modifications Still Do Not Transfer at 1-3B: A 2020-2026 Update to Narang et al. (2021) with Downstream Evaluation and a Noise Floor | R4 — the methodological case for gating on a downstream metric with a measured multi-seed noise floor rather… | [notes](references/notes/zhao2026stilltransfer.md) · [pdf](references/pdf/2605.20798.pdf) |
| `gu2016copying` | CopyNet: Incorporating Copying Mechanism in Seq2Seq | §5.3 and R9 — copy and generate logits in ONE softmax, the exact form of SCMD's pointer head; the competition through the shared normaliser is the design, not a defect | [notes](references/notes/gu2016copying.md) · [pdf](references/pdf/1603.06393.pdf) |
| `turc2019wellread` | Well-Read Students Learn Better (24 miniature BERTs) | §5.2 — depth vs width for **bidirectional masked LMs** across 24 pretrained sizes from 4.4M to 110M; 6L/512H beats 2L/768H at fewer parameters | [notes](references/notes/turc2019wellread.md) · [pdf](references/pdf/1908.08962.pdf) |
| `nguyen2019transformers` | Transformers without Tears (ScaleNorm / PreNorm) | §5.2 — PreNorm and ScaleNorm at low resource and at WMT scale, with opposite verdicts; the real source of the +1.1 BLEU figure withdrawn from `henry2020qknorm` | [notes](references/notes/nguyen2019transformers.md) · [pdf](references/pdf/1910.05895.pdf) |
| `zhang2019rmsnorm` | Root Mean Square Layer Normalization | §5.2/§5.4 — the RMSNorm origin, measured on a `d=512`/8-head encoder-decoder: quality unchanged, 6.9% off the step time | [notes](references/notes/zhang2019rmsnorm.md) · [pdf](references/pdf/1910.07467.pdf) |
| `raffel2020t5` | T5: Exploring the Limits of Transfer Learning | §5.1/§5.2 and R4 — the canonical encoder-decoder, its iso-parameter depth result (+1.93 GLUE), and the params-vs-FLOPs matching argument | [notes](references/notes/raffel2020t5.md) · [pdf](references/pdf/1910.10683.pdf) |
| `xiong2020onlayernorm` | On Layer Normalization in the Transformer Architecture | §5.2 — the `1/√L` gradient-scale argument for pre-norm, and why the 2,000 warmup steps are a speed knob rather than a crash guard | [notes](references/notes/xiong2020onlayernorm.md) · [pdf](references/pdf/2002.04745.pdf) |
| `levine2020depthwidth` | The Depth-to-Width Interplay in Self-Attention | §5.2 — a fitted optimal depth per parameter count (23 layers at 125M) plus the measured "too deep at small size" failure the rest of the depth literature does not price | [notes](references/notes/levine2020depthwidth.md) · [pdf](references/pdf/2006.12467.pdf) |
| `chung2021rethinking` | Rethinking Embedding Coupling in Pre-trained LMs | §5.3 — untying is +0.4 average and not uniform; the lever is decoupling the shapes, which SCMD's tie forbids | [notes](references/notes/chung2021rethinking.md) · [pdf](references/pdf/2010.12821.pdf) |
| `izsak2021budget` | How to Train BERT with an Academic Budget | §5.2/§5.4 — "train large" under a fixed wall clock, against Cramming's "size barely matters"; plus sparse token prediction | [notes](references/notes/izsak2021budget.md) · [pdf](references/pdf/2104.07705.pdf) |
| `so2021primer` | Primer: Searching for Efficient Transformers | §5.2 — squared ReLU as a parameter-free GLU substitute from 20M up, and the authors' own null when the same changes are moved to encoder-decoder masked LM | [notes](references/notes/so2021primer.md) · [pdf](references/pdf/2109.08668.pdf) |
| `tay2022scale` | Scale Efficiently (T5 DeepNarrow) | §5.2 and R4 — encoder-decoder depth scaling over 100+ checkpoints, including encoder-only depth scaling, and the upstream-loss/downstream-quality inversion that justifies gating on pass@1 | [notes](references/notes/tay2022scale.md) · [pdf](references/pdf/2109.10686.pdf) |
| `shleifer2021normformer` | NormFormer: Extra Normalization | §5.2 and R8 — pre-norm's gradient-magnitude mismatch and three cheap fixes, measured from 125M with an MLM arm | [notes](references/notes/shleifer2021normformer.md) · [pdf](references/pdf/2110.09456.pdf) |
| `wang2022magneto` | MAGNETO / Foundation Transformers | §5.2/§5.1 — Sub-LN plus separate encoder and decoder initialisation constants and an explicit cross-attention policy; contradicts DeepNet's own printed direction | [notes](references/notes/wang2022magneto.md) · [pdf](references/pdf/2210.06423.pdf) |
| `geiping2023cramming` | Cramming: a Language Model on One GPU in One Day | §5.2/§5.4 — SCMD's exact budget, every architecture line re-ablated; architecture buys ~2 GLUE points and architecture *shape* buys nothing | [notes](references/notes/geiping2023cramming.md) · [pdf](references/pdf/2212.14034.pdf) |
| `portes2023mosaicbert` | MosaicBERT: a Bidirectional Encoder for Fast Pretraining | §5.2/§8.1 — a 5-seed Pareto curve at 137M, the GLU parameter policy opposite to Cramming's, and bf16 LayerNorm | [notes](references/notes/portes2023mosaicbert.md) · [pdf](references/pdf/2312.17482.pdf) |
| `warner2024modernbert` | ModernBERT | §5.2/§5.3 — 149M at `d=768` spent on 22 layers with a 1.5×d GeGLU FFN, the direct counterpart to SCMD's 14 wide-FFN layers; LayerNorm≈RMSNorm, GeGLU≈SwiGLU | [notes](references/notes/warner2024modernbert.md) · [pdf](references/pdf/2412.13663.pdf) |
| `walsh2025olmo2` | OLMo 2 | §5.2 and R8 — norm placement and QK-norm work only together (the `henry2020qknorm` confound, reproduced deliberately); depth-scaled init measured and abandoned | [notes](references/notes/walsh2025olmo2.md) · [pdf](references/pdf/2501.00656.pdf) |
| `michel2019heads` | Are Sixteen Heads Really Better than One? | §5.2 — cross-attention heads priced separately from self-attention heads: >60% pruned is catastrophic, self-attention survives at 20% | [notes](references/notes/michel2019heads.md) · [pdf](references/pdf/1905.10650.pdf) |
| `wang2019deeptransformer` | Learning Deep Transformer Models for MT | §5.2 — 144M with a 25-layer encoder = 257M wide, decoder held at 6; and post-norm does not train past L = 20 where pre-norm does | [notes](references/notes/wang2019deeptransformer.md) · [pdf](references/pdf/1906.01787.pdf) |
| `xiao2019sharedattention` | Sharing Attention Weights for Fast Transformer | §5.2/§5.4 — cross-attention frequency swept independently: recompute every 3rd decoder layer for +0.06 BLEU and +38.8% throughput | [notes](references/notes/xiao2019sharedattention.md) · [pdf](references/pdf/1906.11024.pdf) |
| `lan2020albert` | ALBERT | §5.2/§5.3 — cross-layer sharing as a *regulariser* in a bidirectional masked LM; share attention (81.7 at 64M > 81.6 at 89M), never FFN | [notes](references/notes/lan2020albert.md) · [pdf](references/pdf/1909.11942.pdf) |
| `fan2020layerdrop` | LayerDrop / structured dropout | §5.2/§8.1 and R8 — 12 encoder layers reach 30.2 BLEU where the unregularised model diverges; depth regularisation aimed at small-corpus overfitting | [notes](references/notes/fan2020layerdrop.md) · [pdf](references/pdf/1909.11556.pdf) |
| `bhojanapalli2020lowrank` | Low-Rank Bottleneck in Multi-head Attention | §5.2 — head size should be compared to sequence length, not to `d/h`; SCMD's 64 against `Ly = 384`, and a warning against more heads at fixed `d` | [notes](references/notes/bhojanapalli2020lowrank.md) · [pdf](references/pdf/2002.07028.pdf) |
| `huang2020tfixup` | T-Fixup | §5.2/§8.1 — a **third**, contradicting encoder-decoder init derivation; removes warmup and LayerNorm; overfits past 50 layers on 160k pairs (the small-data depth ceiling) | [notes](references/notes/huang2020tfixup.md) · *no pdf* |
| `xu2021tradinglayers` | Trading Decoder for Encoder Layers | §5.2 — the whole 6-6 → 11-1 curve at constant depth: +0.65 at 8-4, −1.59 at 11-1. The optimum keeps four decoder layers | [notes](references/notes/xu2021tradinglayers.md) · [pdf](references/pdf/2003.09586.pdf) |
| `yang2020sublayer` | On the Sub-layer Functionalities of Transformer Decoder | §5.1/§5.2 — cross-attention leads the decoder's representation trajectory; the decoder FFN drops for 0.1–0.3 BLEU and 11–14% of train and inference time | [notes](references/notes/yang2020sublayer.md) · [pdf](references/pdf/2010.02648.pdf) |
| `kasai2021deepshallow` | Deep Encoder, Shallow Decoder | §5.2 and R4 — the deep-encoder trade **reverses under parallel decoding**: free for AR, −0.60 BLEU for the iterative NAR arm, because a parallel decoder must compute target order | [notes](references/notes/kasai2021deepshallow.md) · [pdf](references/pdf/2006.10369.pdf) |
| `reid2021subformer` | Subformer | §5.2/§5.3 — ALBERT's sharing strategies in a *generative* encoder-decoder: naive all-sharing costs half the BLEU; keep the first and last layer unshared; 122M shared = 210M unshared | [notes](references/notes/reid2021subformer.md) · [pdf](references/pdf/2101.00234.pdf) |
| `takase2021sharing` | Lessons on Parameter Sharing across Layers | §5.2 — 61M cycling a 6-layer block over 18 layers beats a genuinely-18-deep 149M and a 210M wide model; SCMD's two tiers are literal rows | [notes](references/notes/takase2021sharing.md) · [pdf](references/pdf/2104.06022.pdf) |
| `chang2023pointer` | Revisiting Pointer Networks (softmax bottleneck) | §5.3 and R9 — **the missing ablation**: gate vs sentinel vs one-softmax within 0.15 ppl at 133M and 0.03 at 371M; the gain is rank, not copying | [notes](references/notes/chang2023pointer.md) · [pdf](references/pdf/2305.12289.pdf) |
| `tao2024scalingvocab` | Scaling Laws with Vocabulary | §5.3/§2.3 — vocabulary parameters scale *slower* than body parameters (`γ ≈ 0.83`), and under data constraint the empirical optimum moves 16K → 10K | [notes](references/notes/tao2024scalingvocab.md) · [pdf](references/pdf/2407.13623.pdf) |
| `lee2026loopmdm` | LoopMDM | §5.2 — depth measured **inside** masked diffusion at `d = 512`/8 heads; looping a small early-middle block beats a 21-layer baseline at matched per-step FLOPs | [notes](references/notes/lee2026loopmdm.md) · [pdf](references/pdf/2605.26106.pdf) |
| `carballo2026recursivemdm` | Recursive Scaling in MDMs | §5.2/§8.1 and C1 — 10.6M looped = 53.1M single-pass on Sudoku, and recursion partially substitutes for denoising steps (15 passes ≈ 40) | [notes](references/notes/carballo2026recursivemdm.md) · [pdf](references/pdf/2606.18022.pdf) |

**Tier G.2 — Context length**

| key | paper | substantiates | local |
|---|---|---|---|
| `ainslie2023colt5` | CoLT5: Faster Long-Range Transformers with Conditional Computation | whitepaper §5.2/§5.4 — conditional computation over items, aimed at the fact that 61 of SCMD's 64 slots are… | [notes](references/notes/ainslie2023colt5.md) · [pdf](references/pdf/2303.09752.pdf) |
| `chen2024densex` | Dense X Retrieval: What Retrieval Granularity Should We Use? | whitepaper §5.2/§8.1 — the K x Lp budget split, framed as allocation of a fixed token budget across a fixed… | [notes](references/notes/chen2024densex.md) · [pdf](references/pdf/2312.06648.pdf) |
| `cuconasu2024powerofnoise` | The Power of Noise: Redefining Retrieval for RAG Systems | whitepaper §7.1 — the composition of the K=64 slot set; §10 R2; §7.1 GAP-M2-002. | [notes](references/notes/cuconasu2024powerofnoise.md) · [pdf](references/pdf/2401.14887.pdf) |
| `dejong2023fido` | FiDO: Fusion-in-Decoder optimized for stronger performance and faster inference | whitepaper §5.2/§5.4 — closed-form FLOP and operational-intensity expressions for a K-item encoder plus a… | [notes](references/notes/dejong2023fido.md) · [pdf](references/pdf/2212.08153.pdf) |
| `haviv2022nopos` | Transformer Language Models without Positional Encodings Still Learn Positional Information | whitepaper §5.1/§8.1 — SCMD's learned absolute positional embeddings in two bidirectional stacks; settles… | [notes](references/notes/haviv2022nopos.md) · [pdf](references/pdf/2203.16634.pdf) |
| `hofstatter2023fidlight` | FiD-Light: Efficient and Effective Retrieval-Augmented Text Generation | whitepaper §5.2 — the per-slot latent-bottleneck option (keep only the first k encoder vectors of each… | [notes](references/notes/hofstatter2023fidlight.md) · [pdf](references/pdf/2209.14290.pdf) |
| `hsia2025ragged` | RAGGED: Towards Informed Design of Scalable and Stable RAG Systems | whitepaper §7.1/§5.2 — how quality scales with the number of retrieved items, and the finding that the answer… | [notes](references/notes/hsia2025ragged.md) · [pdf](references/pdf/2403.09040.pdf) |
| `izacard2021fid` | Leveraging Passage Retrieval with Generative Models for Open Domain Question Answering | whitepaper §5.1/§5.2 — SCMD's premise encoder IS Fusion-in-Decoder; the only measurement of how quality… | [notes](references/notes/izacard2021fid.md) · [pdf](references/pdf/2007.01282.pdf) |
| `jaegle2022perceiverio` | Perceiver IO: A General Architecture for Structured Inputs & Outputs | whitepaper §5.2 — the latent-bottleneck alternative to cross-attending over a 5,248-position memory; §5.3… | [notes](references/notes/jaegle2022perceiverio.md) · [pdf](references/pdf/2107.14795.pdf) |
| `kazemnejad2023nope` | The Impact of Positional Encoding on Length Generalization in Transformers | whitepaper §5.1/§8.1 — the reference from-scratch comparison of APE/RoPE/ALiBi/T5-bias/NoPE at ~107M, and the… | [notes](references/notes/kazemnejad2023nope.md) · [pdf](references/pdf/2305.19466.pdf) |
| `ke2021tupe` | Rethinking Positional Encoding in Language Pre-training | whitepaper §5.1/§8.1 — the closest setting in the literature to SCMD's encoder: a bidirectional stack at… | [notes](references/notes/ke2021tupe.md) · [pdf](references/pdf/2006.15595.pdf) |
| `lasri2022wordorder` | Word Order Matters when you Increase Masking | whitepaper §6 x §5.1 — the interaction between mask rate and the value of positional information, in a… | [notes](references/notes/lasri2022wordorder.md) · [pdf](references/pdf/2211.04427.pdf) |
| `liu2024lostinmiddle` | Lost in the Middle: How Language Models Use Long Contexts | whitepaper §5.1 — the magnitude of the position bias SCMD's structural invariance removes; §9's shuffled… | [notes](references/notes/liu2024lostinmiddle.md) · [pdf](references/pdf/2307.03172.pdf) |
| `press2022alibi` | Train Short, Test Long: Attention with Linear Biases Enables Input Length Extrapolation | whitepaper §5.1/§8.1 — the implementation cost of each positional scheme, which is what decides whether… | [notes](references/notes/press2022alibi.md) · [pdf](references/pdf/2108.12409.pdf) |
| `sinha2022curiousape` | The Curious Case of Absolute Position Embeddings | whitepaper §5.1 — the failure mode of learned absolute position tables (position-specific overfitting), and… | [notes](references/notes/sinha2022curiousape.md) · [pdf](references/pdf/2210.12574.pdf) |
| `wang2025blockattention` | Block-Attention for Efficient Prefilling | whitepaper §5.1 — the direct ablation of SCMD's core structural choice: block-diagonal attention over K… | [notes](references/notes/wang2025blockattention.md) · [pdf](references/pdf/2409.15355.pdf) |
| `wang2025pine` | Eliminating Position Bias of Language Models: A Mechanistic Approach | whitepaper §5.1 — the only head-to-head comparison of two DIFFERENT provably position-invariant… | [notes](references/notes/wang2025pine.md) · [pdf](references/pdf/2407.01100.pdf) |
| `su2024roformer` | RoFormer: Enhanced Transformer with Rotary Position Embedding | whitepaper §5.1/§8.1 — the RoPE primary source; its BERT-base bidirectional arm wins on MLM loss and loses on 5 of 6 GLUE tasks | [notes](references/notes/su2024roformer.md) · [pdf](references/pdf/2104.09864.pdf) |
| `shaw2018relative` | Self-Attention with Relative Position Representations | whitepaper §5.1/§5.2 — the relative-bias origin; `k = 0` (no position) halves BLEU in a non-causal stack and `k = 2` is already the plateau | [notes](references/notes/shaw2018relative.md) · [pdf](references/pdf/1803.02155.pdf) |
| `ruoss2023randomized` | Randomized Positional Encodings | whitepaper §5.1/§7.1 — the closest analogue of SCMD's `BASE` shuffle, with the negative control; on a permutation-invariant task the learned absolute table is the worst option | [notes](references/notes/ruoss2023randomized.md) · [pdf](references/pdf/2305.16843.pdf) |
| `krell2022packing` | Efficient Sequence Packing without Cross-contamination | whitepaper §5.2/§5.4 — 50% of tokens are padding at BERT-512, 2× available, and the block-diagonal mask itself costs 4.3% | [notes](references/notes/krell2022packing.md) · [pdf](references/pdf/2107.02027.pdf) |
| `dao2022flashattention` | FlashAttention | whitepaper §5.4 — attention memory is linear, so 5,248 encoder positions do not decide peak VRAM; and `Lp = 80` slots are not attention-bound at all | [notes](references/notes/dao2022flashattention.md) · [pdf](references/pdf/2205.14135.pdf) |
| `dao2024flashattention2` | FlashAttention-2 | whitepaper §5.4 — the kernel SCMD runs, the 72%-MFU ceiling, and the block-skipping and occupancy arguments that put the `K` axis in the batch dimension | [notes](references/notes/dao2024flashattention2.md) · [pdf](references/pdf/2307.08691.pdf) |
| `zhai2023bytetransformer` | ByteTransformer | whitepaper §5.4 — the padding penalty decomposed by module in a bidirectional encoder at lengths 64–384: 24.7% from un-padding the non-attention stack alone | [notes](references/notes/zhai2023bytetransformer.md) · [pdf](references/pdf/2210.03052.pdf) |
| `dong2024flexattention` | FlexAttention | whitepaper §5.2/§5.4 — SCMD's encoder mask is a document mask; a materialised boolean mask is 5.49–8.00× slower and degrades with length | [notes](references/notes/dong2024flexattention.md) · [pdf](references/pdf/2412.05496.pdf) |
| `zhao2024seqcomposition` | Analysing The Impact of Sequence Composition on Language Model Pre-Training | whitepaper §5.1/§5.4 — intra-document (block-diagonal) masking in from-scratch pre-training at 1.3B: best on all three axes, 4.0% slower | [notes](references/notes/zhao2024seqcomposition.md) · [pdf](references/pdf/2402.13991.pdf) |
| `ding2024truncations` | Fewer Truncations Improve Language Modeling | whitepaper §5.2 — what the `Lp` gate trades away if over-length premises are truncated: up to 58.3% of closed-domain hallucination is truncation-caused | [notes](references/notes/ding2024truncations.md) · [pdf](references/pdf/2404.10830.pdf) |
| `hsieh2024foundinmiddle` | Found in the Middle | whitepaper §5.1/§9 — attention decomposes as relevance + positional bias; SCMD has no slot index, so the bias term cancels rather than averaging | [notes](references/notes/hsieh2024foundinmiddle.md) · [pdf](references/pdf/2406.16008.pdf) |
| `levy2024sametask` | Same Task, More Tokens | whitepaper §5.2/§7.1 — with position and distraction controlled away, length alone still costs 0.92 → 0.68; `K` is never free | [notes](references/notes/levy2024sametask.md) · [pdf](references/pdf/2402.14848.pdf) |
| `lu2022fantastically` | Fantastically Ordered Prompts | whitepaper §5.1/§9 — the price of not being permutation-invariant: ~85% to chance across orderings of four i.i.d. items | [notes](references/notes/lu2022fantastically.md) · [pdf](references/pdf/2104.08786.pdf) |
| `ratner2023pcw` | Parallel Context Windows | whitepaper §5.1/§7.1 — the only system that reuses the same positions across parallel items, i.e. SCMD's encoder; diminishing returns at `B = 5–7` | [notes](references/notes/ratner2023pcw.md) · [pdf](references/pdf/2212.10947.pdf) |
| `jin2025longcontextrag` | Long-Context LLMs Meet RAG | whitepaper §7.1/R2 — quality vs item count is non-monotone with a strong retriever and monotone with BM25; training with distractors flattens it | [notes](references/notes/jin2025longcontextrag.md) · [pdf](references/pdf/2410.05983.pdf) |
| `wagstaff2019limitations` | On the Limitations of Representing Functions on Sets | whitepaper §5.1/§5.2 — Deep Sets' sufficiency theorem corrected; bounds every latent-bottleneck option at `L ≥ K = 64` | [notes](references/notes/wagstaff2019limitations.md) · [pdf](references/pdf/1901.09006.pdf) |
| `wu2025positionbias` | On the Emergence of Position Bias in Transformers | whitepaper §5.1/R5 — position bias comes from causal masking and relative PEs; SCMD has neither across slots, and a shuffled `BASE` removes the data half too | [notes](references/notes/wu2025positionbias.md) · [pdf](references/pdf/2502.01951.pdf) |
| `wang2021posbert` | On Position Embeddings in BERT | whitepaper §5.1 — 13 positional schemes inside one bidirectional MLM pre-training run; the learned absolute table is never notably beaten, and it wins by special-casing an unshiftable fixed-role position | [notes](references/notes/wang2021posbert.md) · *no pdf* |
| `he2021deberta` | DeBERTa | whitepaper §5.1 — absolute positions moved from the input layer to the decoding head, ablated at base scale: 0.1–1.4 points | [notes](references/notes/he2021deberta.md) · [pdf](references/pdf/2006.03654.pdf) |
| `sinha2021maskedorder` | Order Word Matters Pre-training for Little | whitepaper §5.1 — shuffling word order in MLM pre-training costs 3.3 GLUE points; **removing the position table costs far more** | [notes](references/notes/sinha2021maskedorder.md) · [pdf](references/pdf/2104.06644.pdf) |
| `clark2019bertattention` | What Does BERT Look At? | whitepaper §5.1/§5.2 — >50% of attention in layers 6–10 lands on `[SEP]`, 1.6% of positions, with near-zero gradient: the no-op | [notes](references/notes/clark2019bertattention.md) · [pdf](references/pdf/1906.04341.pdf) |
| `kobayashi2020attention` | Attention is Not Only a Weight | P4 instrumentation — measure `‖α·f(x)‖`, not `α`; weight and contribution are negatively correlated on exactly the content-free tokens | [notes](references/notes/kobayashi2020attention.md) · [pdf](references/pdf/2004.10102.pdf) |
| `bondarenko2023quantizable` | Quantizable Transformers | whitepaper §5.2/R8 — the softmax's Σ=1 forces a no-op sink; gated attention gives one for ≈`d_model` params/layer, measured on BERT-base MLM from scratch | [notes](references/notes/bondarenko2023quantizable.md) · [pdf](references/pdf/2306.12929.pdf) |
| `darcet2024registers` | Vision Transformers Need Registers | whitepaper §5.2 — a bidirectional stack recycles redundant positions as scratch; `N` register tokens remove it at no quality cost, one is enough | [notes](references/notes/darcet2024registers.md) · [pdf](references/pdf/2309.16588.pdf) |
| `mutisya2026attentionsinks` | Attention Sinks in Multilingual NMT | whitepaper §5.1/§9 — 83–91% of **cross-attention** mass on non-content source tokens in an encoder-decoder; any attention statistic must renormalise over content first | [notes](references/notes/mutisya2026attentionsinks.md) · [pdf](references/pdf/2605.01229.pdf) |
| `schlatt2025setencoder` | Set-Encoder | whitepaper §5.1 — `k = 100` items, positions restarting at zero per item, trained and permutation-invariant: `K = 64` is no longer unsupported | [notes](references/notes/schlatt2025setencoder.md) · [pdf](references/pdf/2404.06912.pdf) |
| `zeng2022boosting` | Boosting Distributed Training of the Unpadded BERT Model | whitepaper §5.2/§5.4 — the un-padded training layout (`cu_seqlens`), length grouping, and why the load-imbalance objection is a cluster objection | [notes](references/notes/zeng2022boosting.md) · [pdf](references/pdf/2208.08124.pdf) |
| `ivanov2021datamovement` | Data Movement Is All You Need | whitepaper §5.4 — 39% of BERT training runtime sits in operators holding 0.2% of the flop; padding costs its share of runtime, not of FLOPs | [notes](references/notes/ivanov2021datamovement.md) · [pdf](references/pdf/2007.00072.pdf) |
| `zhang2024raft` | RAFT | whitepaper §7.1/R2 — training with distractors beats training without; `P = 100%` gold is measured sub-optimal, and C1 forecloses the alternative | [notes](references/notes/zhang2024raft.md) · [pdf](references/pdf/2403.10131.pdf) |
| `chowdhury2026middleatbirth` | Lost in the Middle at Birth | whitepaper §5.1/R5 — the U-shape is causal masking + residuals at initialization, identical with and without RoPE; SCMD has no causal mask | [notes](references/notes/chowdhury2026middleatbirth.md) · [pdf](references/pdf/2603.10123.pdf) |

**Tier G.3 — Diffusion-LM hyperparameters**

| key | paper | substantiates | local |
|---|---|---|---|
| `austin2021d3pm` | Structured Denoising Diffusion Models in Discrete State-Spaces | whitepaper §6 — provenance of the absorbing-state formulation and of the linear masking schedule; the… | [notes](references/notes/austin2021d3pm.md) · [pdf](references/pdf/2107.03006.pdf) |
| `chao2025mdmprime` | Beyond Masked and Unmasked: Discrete Diffusion Models via Partial Masking | whitepaper §6 — masking granularity, **against** `p_tac = 0.5`: finer-than-token wins (OWT PPL 21.52 → 15.36) | [notes](references/notes/chao2025mdmprime.md) · [pdf](references/pdf/2505.18495.pdf) |
| `dieleman2022cdcd` | Continuous diffusion for categorical data | whitepaper §6 — time sampling and conditioning-mask construction; §8.1 — sampling-step spacing | [notes](references/notes/dieleman2022cdcd.md) · [pdf](references/pdf/2211.15089.pdf) |
| `fujinuma2026infilling` | Unlocking Prompt Infilling Capability for Diffusion Language Models | whitepaper §6 conditioning — the measured cost of never corrupting the conditioning block | [notes](references/notes/fujinuma2026infilling.md) · [pdf](references/pdf/2604.03677.pdf) |
| `jia2025stablemdm` | Bringing Stability to Diffusion: Decomposing and Reducing Variance of Training Masked Diffusion Models | R8 (MDM training instability); whitepaper §6/§8.1 time sampling; R4 (variance is not matched between the MDM… | [notes](references/notes/jia2025stablemdm.md) · [pdf](references/pdf/2511.18159.pdf) |
| `kim2025tokenordering` | Train for the Worst, Plan for the Best: Understanding Token Ordering in Masked Diffusions | whitepaper §8.1 sampling ('confidence-ordered unmasking'); R5; R4 as a small-scale MDM-vs-ordered-AR precedent | [notes](references/notes/kim2025tokenordering.md) · [pdf](references/pdf/2502.06768.pdf) |
| `kingma2021vdm` | Variational Diffusion Models | whitepaper §6/§8.1 — how `t` is sampled; the schedule-invariance theorem MD4 transports to discrete data | [notes](references/notes/kingma2021vdm.md) · [pdf](references/pdf/2107.00630.pdf) |
| `nichol2021improvedddpm` | Improved Denoising Diffusion Probabilistic Models | whitepaper §6/§8.1 — importance sampling of `t`; the origin of the cosine schedule | [notes](references/notes/nichol2021improvedddpm.md) · [pdf](references/pdf/2102.09672.pdf) |
| `ou2024radd` | Your Absorbing Discrete Diffusion Secretly Models the Conditional Distributions of Clean Data | whitepaper §5/§6 (the timestep input); §6 loss weighting; §8.1 step count; C1 | [notes](references/notes/ou2024radd.md) · [pdf](references/pdf/2406.03736.pdf) |
| `peng2025pathplanning` | Path Planning for Diffusion Language Model Sampling | whitepaper §8.1 sampling and C3 (verifier-guided repair); R5 | [notes](references/notes/peng2025pathplanning.md) · [pdf](references/pdf/2502.03540.pdf) |
| `schiff2025guidance` | Simple Guidance Mechanisms for Discrete Diffusion Models | whitepaper §6 conditioning / §8.1 sampling; R4 | [notes](references/notes/schiff2025guidance.md) · [pdf](references/pdf/2412.10193.pdf) |
| `sedykh2026stepsched` | Not All Denoising Steps Are Equal: Model Scheduling for Faster Masked Diffusion Language Models | whitepaper §8.1 — the 32/64-step budget; R8 — a per-`t` sensitivity profile | [notes](references/notes/sedykh2026stepsched.md) · [pdf](references/pdf/2604.02340.pdf) |
| `shi2024md4` | Simplified and Generalized Masked Diffusion for Discrete Data | whitepaper §6 — whether the masking schedule matters; §8.1 — the 32/64-step sampling grid | [notes](references/notes/shi2024md4.md) · [pdf](references/pdf/2406.04329.pdf) |
| `shi2025reweighted` | Demystifying Diffusion Objectives: Reweighted Losses are Better Variational Bounds | whitepaper §6/§8.1 — the `1/t` continuous-time NELBO weight; R4 (pass@1 is a generation metric, not a… | [notes](references/notes/shi2025reweighted.md) · [pdf](references/pdf/2511.19664.pdf) |
| `wang2026blockwise` | On the Trainability of Masked Diffusion Language Models via Blockwise Locality | R8 (training instability at SCMD's scale); R4 (single-seed comparisons are not decisive) | [notes](references/notes/wang2026blockwise.md) · [pdf](references/pdf/2604.24832.pdf) |
| `zheng2024timeagnostic` | Masked Diffusion Models are Secretly Time-Agnostic Masked Models and Exploit Inaccurate Categorical Sampling | whitepaper §6 (the time input) and §8.1 (the sampler); R4 (published MDM-beats-AR text results were partly a… | [notes](references/notes/zheng2024timeagnostic.md) · [pdf](references/pdf/2409.02908.pdf) |
| `benhamu2025ebsampler` | Accelerated Sampling from Masked Diffusion Models via Entropy Bounded Unmasking | whitepaper §8.1 — the 32/64-step budget, priced as joint dependence error; §5.4 — a stopping rule worth 5× NFE | [notes](references/notes/benhamu2025ebsampler.md) · [pdf](references/pdf/2505.24857.pdf) |
| `chen2023analogbits` | Analog Bits (self-conditioning) | whitepaper §5/§6 — the origin of self-conditioning; §8.1 — asymmetric time intervals at low step counts | [notes](references/notes/chen2023analogbits.md) · [pdf](references/pdf/2208.04202.pdf) |
| `ghazvininejad2019maskpredict` | Mask-Predict / CMLM | whitepaper §5.1/§8.1 and R10 — the closest published system to SCMD's decoder, at transformer-base geometry; the null hypothesis for `1/t` | [notes](references/notes/ghazvininejad2019maskpredict.md) · [pdf](references/pdf/1904.09324.pdf) |
| `gong2023diffuseq` | DiffuSeq | whitepaper §6 — *partial noising*, and why a shared stack needs a per-step anchoring hack that SCMD's encoder does not; R10 | [notes](references/notes/gong2023diffuseq.md) · [pdf](references/pdf/2210.08933.pdf) |
| `joshi2020spanbert` | SpanBERT | whitepaper §6 — span-vs-token masking, including the task where token masking wins | [notes](references/notes/joshi2020spanbert.md) · [pdf](references/pdf/1907.10529.pdf) |
| `kim2025rainbowpadding` | Rainbow Padding | **R10** — `<eos>` overflow, 0.9% vs 34.3%; and the finding that SCMD's stated mitigation overshoots | [notes](references/notes/kim2025rainbowpadding.md) · [pdf](references/pdf/2510.03680.pdf) |
| `kim2026confidenceshortcut` | The Confidence Shortcut | whitepaper §8.1, R5 — confidence decoding at SCMD's scale; §6 — confidence-aligned training is catastrophic, plain random masking is not | [notes](references/notes/kim2026confidenceshortcut.md) · [pdf](references/pdf/2605.29123.pdf) |
| `levine2021pmimasking` | PMI-Masking | whitepaper §6 — the shortcut mechanism behind `p_tac`, measured against tokens-per-unit; §2.3/C2 — its plateau under data scarcity | [notes](references/notes/levine2021pmimasking.md) · [pdf](references/pdf/2010.01825.pdf) |
| `lewis2020bart` | BART | whitepaper §6 — span-vs-token corruption on a 6+6 encoder-decoder, and the length-hiding mechanism SCMD cannot use | [notes](references/notes/lewis2020bart.md) · [pdf](references/pdf/1910.13461.pdf) |
| `li2026granularity` | Noise Level as a Granularity Axis (NDGC) | whitepaper §6 — `p_tac` should be a function of `t`; conditional masked diffusion with an uncorrupted context | [notes](references/notes/li2026granularity.md) · [pdf](references/pdf/2606.21802.pdf) |
| `lou2024sedd` | SEDD (score entropy discrete diffusion) | whitepaper §6 — the alternative parameterisation; conditioning for free by Bayes' rule, which reframes what SCMD's encoder buys | [notes](references/notes/lou2024sedd.md) · [pdf](references/pdf/2310.16834.pdf) |
| `tay2023ul2` | UL2 (Mixture-of-Denoisers) | whitepaper §6 — the only ablation of mixing masking granularities in one objective; the mode token SCMD lacks | [notes](references/notes/tay2023ul2.md) · [pdf](references/pdf/2205.05131.pdf) |
| `ye2024dinoiser` | DINOISER | whitepaper §6/§8.1 — the case against training at the low-corruption end; R2 — "neglecting source conditions" | [notes](references/notes/ye2024dinoiser.md) · [pdf](references/pdf/2302.10025.pdf) |
| `zheng2024rdm` | RDM (reparameterized discrete diffusion) | whitepaper §6 — the ELBO is a reweighted CE, invariant to the sampler's routing distribution; §8.1 — confidence top-k derived, not assumed | [notes](references/notes/zheng2024rdm.md) · [pdf](references/pdf/2302.05737.pdf) |
| `cardei2026selfcond` | Simple Self-Conditioning Adaptation for MDMs | §5/§6 — the first self-conditioning ablation inside a masked diffusion: 45% generative PPL, 0 likelihood; Analog Bits' λ = 0.5 captures under a third of it | [notes](references/notes/cardei2026selfcond.md) · [pdf](references/pdf/2604.26985.pdf) |
| `catruna2026induction` | Induction in Both Directions | §5.3/R9 — the copy circuit forms in an MDM, is **local**, and at matched visibility does not beat AR; implicit timestep computed at layer 0 | [notes](references/notes/catruna2026induction.md) · [pdf](references/pdf/2607.15893.pdf) |
| `clark2020electra` | ELECTRA | §6 — plausible-token corruption instead of `[MASK]` is worth **+0.2 GLUE**; the 2.6 points is the all-positions loss support a diffusion NELBO cannot have | [notes](references/notes/clark2020electra.md) · [pdf](references/pdf/2003.10555.pdf) |
| `frkovic2026remasking` | Re-evaluating Confidence Remasking | **C3** — 75–95% of remasked positions come back the same token; repair is bounded by proposal, not detection | [notes](references/notes/frkovic2026remasking.md) · [pdf](references/pdf/2606.12232.pdf) |
| `he2023diffusionbert` | DiffusionBERT (spindle schedule) | §5/§6 — a from-scratch absorbing diffusion **needs** its timestep input (125.15 vs 82.34 PPL); masking rate as a function of per-token entropy | [notes](references/notes/he2023diffusionbert.md) · [pdf](references/pdf/2211.15029.pdf) |
| `huang2022datransformer` | DA-Transformer | **R4** — no-KD parity replicated, with 3 seeds and σ; the parity needs a beam search, and without it the raw gap is 5× wider | [notes](references/notes/huang2022datransformer.md) · [pdf](references/pdf/2205.07459.pdf) |
| `huang2026uncode` | Decoding Biases in MDMs (UNCODE) | §8.1/R5/R9 — trivial-token bias 40% vs 20%; confidence loses 18.8 points to semi-AR on sequential reasoning and wins 21.6 on planning | [notes](references/notes/huang2026uncode.md) · [pdf](references/pdf/2508.13021.pdf) |
| `liu2025ddpd` | DDPD (planner + denoiser) | §8.1/R5/R9 — a scalar planner logit per position replaces confidence across a heterogeneous softmax; Remark 3.2 is C3's formal limit | [notes](references/notes/liu2025ddpd.md) · [pdf](references/pdf/2410.06264.pdf) |
| `nie2026illada` | iLLaDA (8B from-scratch MDM) | §6/§8.1 — the `1/t` weight and `t ~ U[0,1]` with no floor at 8B/12T; variable-length generation instead of a `<pad>` tail | [notes](references/notes/nie2026illada.md) · [pdf](references/pdf/2606.25331.pdf) |
| `piskorz2026masks` | Masks Can Be Distracting | §6/§5.1 — locality bias traced to the `1/t` weight; appended masks cost a from-scratch 8B 23–27 points against a 3–10 point control | [notes](references/notes/piskorz2026masks.md) · [pdf](references/pdf/2511.21338.pdf) |
| `singh2023codefusion` | CodeFusion | **R4** — on code at 75M, diffusion is 1.8 behind AR at top-1 and 4.5 ahead at top-5; the gate's metric is the one it is weakest on | [notes](references/notes/singh2023codefusion.md) · [pdf](references/pdf/2310.17680.pdf) |
| `yao2026prediff` | PreDiff-LM | **R4/R11** — AR 18.9 vs diffusion 28.7 PPL at 355M, gap narrowing 14.1 → 2.0 with scale; AR init is worth 44× in steps | [notes](references/notes/yao2026prediff.md) · [pdf](references/pdf/2607.25157.pdf) |
| `zhou2020understanding` | Understanding KD in NAT | **R4** — the raw-target penalty falls 8.88 → 1.35 BLEU with refinement passes; SCMD runs 32–64 | [notes](references/notes/zhou2020understanding.md) · [pdf](references/pdf/1911.02727.pdf) |

**Tier G.4 — Pretraining design**

| key | paper | substantiates | local |
|---|---|---|---|
| `ajroldi2025averaging` | When, Where and Why to Average Weights? | whitepaper §8.1 EMA 0.999 (EMA weights are what gets evaluated) | [notes](references/notes/ajroldi2025averaging.md) · [pdf](references/pdf/2502.06761.pdf) |
| `bergsma2025d2z` | Straight to Zero: Why Linearly Decaying the Learning Rate to Zero Works Best for LLMs | whitepaper §8.1 'cosine peak->3e-5' and wd 0.1 | [notes](references/notes/bergsma2025d2z.md) · [pdf](references/pdf/2502.15938.pdf) |
| `dangelo2024weightdecay` | Why Do We Need Weight Decay in Modern Deep Learning? | whitepaper §8.1 wd 0.1 and bf16 autocast | [notes](references/notes/dangelo2024weightdecay.md) · [pdf](references/pdf/2310.04415.pdf) |
| `hagele2024cooldown` | Scaling Laws and Compute-Optimal Training Beyond Fixed Training Durations | whitepaper §8.1 LR schedule and EMA 0.999; the multi-configuration-in-a-week constraint | [notes](references/notes/hagele2024cooldown.md) · [pdf](references/pdf/2405.18392.pdf) |
| `hu2024minicpm` | MiniCPM: Unveiling the Potential of Small Language Models with Scalable Training Strategies | whitepaper §8.1 LR schedule (origin of WSD) and effective batch | [notes](references/notes/hu2024minicpm.md) · [pdf](references/pdf/2404.06395.pdf) |
| `kosson2024warmup` | Analyzing & Reducing the Need for Learning Rate Warmup in GPT Training | whitepaper §8.1 warmup 2,000 optimizer steps | [notes](references/notes/kosson2024warmup.md) · [pdf](references/pdf/2410.23922.pdf) |
| `li2025steplaw` | Predictable Scale: Part I, Step Law – Optimal Hyperparameter Scaling Law in Large Language Model Pre-training | whitepaper §8.1 peak LR (6e-4 / 3e-4) and effective batch — closed-form optima for both, fitted over 3,700… | [notes](references/notes/li2025steplaw.md) · [pdf](references/pdf/2503.04715.pdf) |
| `lingle2024mutransfer` | An Empirical Study of µP Learning Rate Transfer | whitepaper §8.1 peak LR transfer and wd 0.1 under torch.optim.AdamW | [notes](references/notes/lingle2024mutransfer.md) · [pdf](references/pdf/2404.05728.pdf) |
| `mccandlish2018noisescale` | An Empirical Model of Large-Batch Training | whitepaper §8.1 effective batch 64 / micro-batch 32 x accum 2 | [notes](references/notes/mccandlish2018noisescale.md) · [pdf](references/pdf/1812.06162.pdf) |
| `takase2025spike` | Spike No More: Stabilizing the Pre-training of Large Language Models | whitepaper §8.1 grad clip 1.0; R8; §5's embedding/tying design | [notes](references/notes/takase2025spike.md) · [pdf](references/pdf/2312.16903.pdf) |
| `wang2025adamwwd` | How to set AdamW's weight decay as you scale model and dataset size | whitepaper §8.1 wd 0.1 and the pilot->main LR step | [notes](references/notes/wang2025adamwwd.md) · [pdf](references/pdf/2405.13698.pdf) |
| `wen2025optimizers` | Fantastic Pretraining Optimizers and Where to Find Them | whitepaper §8.1 optimiser + peak LR; R4's matched-baseline methodology | [notes](references/notes/wen2025optimizers.md) · [pdf](references/pdf/2509.02046.pdf) |
| `wettig2023masking` | Should You Mask 15% in Masked Language Modeling? | whitepaper §8.1 effective batch (supervised tokens per step); §6 time sampling | [notes](references/notes/wettig2023masking.md) · [pdf](references/pdf/2202.08005.pdf) |
| `wortsman2023proxies` | Small-scale proxies for large-scale Transformer training instabilities | whitepaper §8.1 grad clip / wd / warmup / peak LR; R8's detectors; R9's logit calibration | [notes](references/notes/wortsman2023proxies.md) · [pdf](references/pdf/2309.14322.pdf) |
| `xue2023repeat` | To Repeat or Not To Repeat: Insights from Scaling LLM under Token-Crisis | whitepaper §8.1 dropout 0.0 encoder / 0.1 decoder; §2.3 / C2's repetition tolerance | [notes](references/notes/xue2023repeat.md) · [pdf](references/pdf/2305.13230.pdf) |
| `yang2022mutransfer` | Tensor Programs V: Tuning Large Neural Networks via Zero-Shot Hyperparameter Transfer | whitepaper §8.1's implicit pilot-tune-then-main-run plan | [notes](references/notes/yang2022mutransfer.md) · [pdf](references/pdf/2203.03466.pdf) |
| `zhang2024criticalbatch` | How Does Critical Batch Size Scale in Pre-training? | whitepaper §8.1 effective batch 64 examples and warmup 2,000 steps | [notes](references/notes/zhang2024criticalbatch.md) · [pdf](references/pdf/2410.21676.pdf) |
| `busbridge2023scaleema` | How to Scale Your EMA | whitepaper §8.1 EMA 0.999 — the decay↔batch scaling rule; SCMD's batch-64 horizon is ~0.35 of one epoch | [notes](references/notes/busbridge2023scaleema.md) · [pdf](references/pdf/2307.13813.pdf) |
| `chen2026augmentation` | Training-Time Augmentation for Data-Constrained Pretraining | whitepaper §8.1 / §2.3 / C2 — 150M, 75M tokens, 100 epochs on a fixed corpus: the closest published run to SCMD's, and the AR baseline bottoms out at epoch 16 | [notes](references/notes/chen2026augmentation.md) · [pdf](references/pdf/2606.16246.pdf) |
| `choi2019comparisons` | On Empirical Comparisons of Optimizers | R4's matched baseline — rankings are dominated by the tuning protocol; §8.1's eps 1e-8 needs defending, not assuming | [notes](references/notes/choi2019comparisons.md) · [pdf](references/pdf/1910.05446.pdf) |
| `gupta2023rewarm` | How to (re)warm your model? | whitepaper §8.1 warmup and P5's bitwise resume — re-warming costs loss even with zero distribution shift | [notes](references/notes/gupta2023rewarm.md) · [pdf](references/pdf/2308.04014.pdf) |
| `hernandez2022repeated` | Scaling Laws and Interpretability of Learning from Repeated Data | whitepaper §2.3 / C2 / R1 — repetition damage is a double descent with a peak in the middle, and it hits copying 3x harder than loss | [notes](references/notes/hernandez2022repeated.md) · [pdf](references/pdf/2205.10487.pdf) |
| `ibrahim2024continual` | Simple and Scalable Strategies to Continually Pre-train LLMs | whitepaper §8.1 LR schedule — cosine ties constant-then-anneal on final loss but commits to a step count; the other does not | [notes](references/notes/ibrahim2024continual.md) · [pdf](references/pdf/2403.08763.pdf) |
| `kumar2024precision` | Scaling Laws for Precision | whitepaper §8.1 bf16 — BF16 serves as the infinite-precision reference across 465 runs; and the floor below which precision stops paying | [notes](references/notes/kumar2024precision.md) · [pdf](references/pdf/2411.04330.pdf) |
| `liu2025muon` | Muon is Scalable for LLM Training | whitepaper §8.1 optimiser; §5.3 / R9 — Muon covers matrices, AdamW covers embeddings and the LM head, and SCMD's output layer straddles the boundary | [notes](references/notes/liu2025muon.md) · [pdf](references/pdf/2502.16982.pdf) |
| `loshchilov2019adamw` | Decoupled Weight Decay Regularization | whitepaper §8.1 wd 0.1 — AdamW's origin, and the only weight-decay normalisation carrying the epoch count | [notes](references/notes/loshchilov2019adamw.md) · [pdf](references/pdf/1711.05101.pdf) |
| `ma2021warmup` | On the Adequacy of Untuned Warmup | whitepaper §8.1 warmup 2,000 steps — the rule is 2/(1-beta2), i.e. 40 steps at SCMD's beta2 | [notes](references/notes/ma2021warmup.md) · [pdf](references/pdf/1910.04209.pdf) |
| `marek2025smallbatch` | Small Batch Size Training for Language Models | whitepaper §8.1 effective batch 64 and beta2 — against gradient accumulation on one device; hold the second-moment half-life fixed in tokens | [notes](references/notes/marek2025smallbatch.md) · [pdf](references/pdf/2507.07101.pdf) |
| `micikevicius2018mixed` | Mixed Precision Training | whitepaper §8.1 fp32 master weights — the origin, and the swamping threshold that makes the master copy load-bearing in the cosine tail | [notes](references/notes/micikevicius2018mixed.md) · [pdf](references/pdf/1710.03740.pdf) |
| `moralesbrotons2024ema` | EMA of Weights: Dynamics and Benefits | whitepaper §8.1 EMA-evaluated — an EMA needs less LR decay, and the best EMA checkpoint is not the last one | [notes](references/notes/moralesbrotons2024ema.md) · [pdf](references/pdf/2411.18704.pdf) |
| `picard2021seed` | torch.manual_seed(3407) is all you need | R4 — the max-min seed spread is several sigma wide, so a one-run-per-arm difference may be a seed | [notes](references/notes/picard2021seed.md) · [pdf](references/pdf/2109.08203.pdf) |
| `sellam2022multiberts` | The MultiBERTs | R4 — 25 pretraining seeds at 110M on a masked objective, plus the Multi-Bootstrap for pretraining-seed variance | [notes](references/notes/sellam2022multiberts.md) · [pdf](references/pdf/2106.16163.pdf) |
| `zamirai2021bfloat16` | Revisiting BFloat16 Training | whitepaper §8.1 bf16 + fp32 masters — the 16-bit penalty is entirely in the weight update, and it worsens as the LR decays | [notes](references/notes/zamirai2021bfloat16.md) · [pdf](references/pdf/2010.06192.pdf) |
| `agarwal2021precipice` | Deep RL at the Edge of the Statistical Precipice | R4 — the method for 3–10 runs per arm: stratified-bootstrap intervals and probability of improvement, not a point estimate | [notes](references/notes/agarwal2021precipice.md) · [pdf](references/pdf/2108.13264.pdf) |
| `defazio2024linear` | Optimal Linear Decay LR Schedules | whitepaper §8.1 schedule — cosine loses to linear below 30 epochs and wins at 30; SCMD runs 100, so the epoch axis and the token axis disagree | [notes](references/notes/defazio2024linear.md) · [pdf](references/pdf/2310.07831.pdf) |
| `everett2024exponents` | Scaling Exponents Across Parameterizations and Optimizers | whitepaper §8.1 `eps 1e-8` — epsilon underflow is a width phenomenon that bites near 1.2B; SCMD's exposure is the `1/t` weight instead | [notes](references/notes/everett2024exponents.md) · [pdf](references/pdf/2407.05872.pdf) |
| `hochlehnert2025soberlook` | A Sober Look at Progress in LM Reasoning | R4 — the decoding seed: Pass@1 std 5–15 points over 20 seeds, `K ≥ 30` draws as the minimal standard, and the same checkpoint scoring differently on five clusters | [notes](references/notes/hochlehnert2025soberlook.md) · [pdf](references/pdf/2504.07086.pdf) |
| `karras2024posthocema` | Analyzing and Improving the Training Dynamics of Diffusion Models | whitepaper §8.1 EMA — the EMA horizon is a diffusion hyperparameter measured on FID, stated as a fraction of training time, and reconstructable post hoc from snapshots | [notes](references/notes/karras2024posthocema.md) · [pdf](references/pdf/2312.02696.pdf) |
| `kumar2025zclip` | ZClip: Adaptive Spike Mitigation | whitepaper §8.1 `grad clip 1.0` — a static threshold under-clips as the gradient-norm distribution drifts; at LR 3e-3 the `c = 1.0` arm does not converge and the adaptive one does | [notes](references/notes/kumar2025zclip.md) · [pdf](references/pdf/2504.02507.pdf) |
| `liu2025dropdropout` | Drop Dropout on Single-Epoch Pretraining | whitepaper §8.1 dropout — the negative control for `xue2023repeat`, on a masked BERT arm: the case for dropout rests entirely on repetition | [notes](references/notes/liu2025dropdropout.md) · [pdf](references/pdf/2505.24788.pdf) |
| `morishita2017minibatch` | Mini-Batch Creation Strategies for NMT | §8.1 accumulation — the one time anyone tested "unequal scored-token counts destabilise the batch loss" and got a null; batch composition matters under Adam, not under SGD | [notes](references/notes/morishita2017minibatch.md) · [pdf](references/pdf/1706.05765.pdf) |
| `naveriani2026asrdlm` | Diffusion Language Models for Speech Recognition | §6/§8.1 — the only measured comparison of the three masked-diffusion loss normalisers; both mask-count normalisers beat length normalisation, at scoring time | [notes](references/notes/naveriani2026asrdlm.md) · [pdf](references/pdf/2604.14001.pdf) |
| `orvieto2025secretsauce` | In Search of Adam's Secret Sauce | whitepaper §8.1 betas — 500+ tuned runs at 160M: set `β1 = β2`; at 410M SCMD's `(0.9, 0.95)` is named *quite suboptimal* | [notes](references/notes/orvieto2025secretsauce.md) · [pdf](references/pdf/2505.21829.pdf) |
| `shen2024powerscheduler` | Power Scheduler | whitepaper §8.1 schedule — WSD's optimal peak LR is still a power law in token count, so WSD moves the step-count commitment rather than removing it | [notes](references/notes/shen2024powerscheduler.md) · [pdf](references/pdf/2408.13359.pdf) |
| `singh2025infiniteschedule` | Beyond Cosine Decay | whitepaper §8.1 schedule — infinite/constant-plateau beats repeated cosine, and beats it on the *first* dataset too; masked (MAE) arm included | [notes](references/notes/singh2025infiniteschedule.md) · [pdf](references/pdf/2503.02844.pdf) |

**Tier G.5 — Scaling and the matched comparison**

| key | paper | substantiates | local |
|---|---|---|---|
| `card2020power` | With Little Power Comes Great Responsibility | R4 — SCMD plans McNemar's test; this specifies what its power depends on (the accuracy difference and the… | [notes](references/notes/card2020power.md) · [pdf](references/pdf/2010.06595.pdf) |
| `feng2025theoreticalmdm` | Theoretical Benefit and Limitation of Diffusion Language Model | R4 and whitepaper §6 sampling — separates token error rate (perplexity) from sequence error rate, which is… | [notes](references/notes/feng2025theoreticalmdm.md) · [pdf](references/pdf/2502.09622.pdf) |
| `gao2025whatmakes` | What Makes Diffusion Language Models Super Data Learners? | R4 and C2 — the ablation decomposing diffusion's data-efficiency advantage into token dropout, MLP dropout… | [notes](references/notes/gao2025whatmakes.md) · [pdf](references/pdf/2510.04071.pdf) |
| `kim2026infinitecompute` | Pre-training under infinite compute | §8.1 and R4 — SCMD's exact regime (fixed small corpus, compute the only slack, many epochs); gives the tuned… | [notes](references/notes/kim2026infinitecompute.md) · [pdf](references/pdf/2509.14786.pdf) |
| `lourie2025unreliable` | Scaling Laws Are Unreliable for Downstream Tasks: A Reality Check | the open item in references/DISCREPANCIES.md that C_crit is a validation-loss crossover while R4's gate is… | [notes](references/notes/lourie2025unreliable.md) · [pdf](references/pdf/2507.00885.pdf) |
| `miller2024errorbars` | Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations | R4 — the missing half of the gate: eval set size, resampling count and minimum detectable effect, none of… | [notes](references/notes/miller2024errorbars.md) · [pdf](references/pdf/2411.00640.pdf) |
| `mollersen2025multiplicity` | Accounting for multiplicity in machine learning benchmark performance | §9 and R4 — SCMD reads five ablations plus R4 off one run against one eval set, and reports the best; this… | [notes](references/notes/mollersen2025multiplicity.md) · [pdf](references/pdf/2303.07272.pdf) |
| `ni2025quokka` | Training Optimal Large Diffusion Language Models | whitepaper §2.3 / §8.1 — the first diffusion-fitted scaling law covering both compute-constrained and… | [notes](references/notes/ni2025quokka.md) · [pdf](references/pdf/2510.03280.pdf) |
| `ni2025superdata` | Diffusion Language Models are Super Data Learners | C2 and R4 — the strongest matched evidence for diffusion's data-efficiency advantage, measured on Python code… | [notes](references/notes/ni2025superdata.md) · [pdf](references/pdf/2511.03276.pdf) |
| `nie2025smdm` | Scaling up Masked Diffusion Models on Text | R4's definition of 'matched' — measures the MDM/AR compute multiplier at 16x for equal validation loss, with… | [notes](references/notes/nie2025smdm.md) · [pdf](references/pdf/2410.18514.pdf) |
| `olausson2026twotemperatures` | A Tale of Two Temperatures: Simple, Efficient, and Diverse Sampling from Diffusion Language Models | R4's metric choice, R5 and C3 — confidence-ordered unmasking maximises single-sample accuracy and collapses… | [notes](references/notes/olausson2026twotemperatures.md) · [pdf](references/pdf/2604.09921.pdf) |
| `peng2025dlmefficiency` | How Efficient Are Diffusion Language Models? A Critical Examination of Efficiency Evaluation Practices | R4 methodology and §5.4's PENDING throughput figures — a taxonomy of how DLM-vs-AR efficiency comparisons are… | [notes](references/notes/peng2025dlmefficiency.md) · [pdf](references/pdf/2510.18480.pdf) |
| `sahoo2026scalingbeyond` | Scaling Beyond Masked Diffusion Language Models | the loss-to-downstream dissociation measured on a reasoning task, plus an independent reproduction of… | [notes](references/notes/sahoo2026scalingbeyond.md) · [pdf](references/pdf/2602.15014.pdf) |
| `vicentino2026controlled` | Autoregressive vs. Masked Diffusion Language Models: A Controlled Comparison | R4 — the only published head-to-head AR-vs-MDLM comparison at SCMD's scale (123-163M parameters, 50M tokens,… | [notes](references/notes/vicentino2026controlled.md) · [pdf](references/pdf/2603.22075.pdf) |
| `vonruette2026dlmscaling` | Scaling Behavior of Discrete Diffusion Language Models | §2.3 / §5.4 / §8.1 — the second independent diffusion scaling law, fitted with batch size and learning rate… | [notes](references/notes/vonruette2026dlmscaling.md) · [pdf](references/pdf/2512.10858.pdf) |
| `xu2026dataconstrained` | Data-Constrained Language Model Pretraining: Improved Regularization and Scaling Laws | R4 directly — re-runs the AR-vs-dLLM data-constrained comparison with the AR arm's regularisation tuned, and… | [notes](references/notes/xu2026dataconstrained.md) · [pdf](references/pdf/2606.06888.pdf) |


---

## Citation hygiene

**All post-cutoff arXiv IDs in this project are real and verified — do not re-litigate them.**
`2606.19315`, `2606.12594`, `2605.16829`, `2601.15593`, `2601.13228` were each fetched and confirmed on
2026-07-29; `2606.01026`, `2606.16700` and `2509.01025` on **2026-08-01**, each with its PDF title page
checked against the expected title. **Tier D repos are pinned by commit and are not dependencies** —
read them at the stage `INDEX.md` names; never import or vendor them.
Nothing in the whitepaper's bibliography is fabricated, and every load-bearing number
(43.0%, R_D\* 513/32, 6M/303M/13B, `C_crit ≈ 192·U^2.174`) is confirmed verbatim against the archived
PDF.

**Prefer `references/pdf/` over re-searching.** The audit found that a web-retrieved summary misreported
`prabhudesai2025diffusion`'s critical-compute fit as `2.12×10^15 · U^2.174` (actual:
`2.12×10^1.956 · U^2.174`), which made a correct constant look 13 orders of magnitude wrong. Quotes in
`notes/` are reproducible with `pdftotext -q references/pdf/<id>.pdf - | grep -n '<phrase>'`.

**When editing `whitepaper.md`:**
- Never alter a figure marked **[m]** — those are this repo's own measurements of mathlib/`node1` and
  are not externally verifiable. **[d]** marks derived quantities; show the derivation.
- Cite by bib key inline (e.g. `` `sahoo2024mdlm` ``) and add a row to Appendix B.
- New external claims need a note file in `references/notes/` with a verbatim quote, not a paraphrase.

**Open items from the audit** (`references/DISCREPANCIES.md`, "Unsourced risks"): ten design risks
surfaced from the sources. Four were added to §10 as **R8–R11** (length-driven diffusion instability,
pointer/vocab logit competition, `<pad>` early termination, cheap AR→diffusion adaptation). The
remaining six are logged but not applied — notably that `C_crit` is a validation-loss crossover while
R4's gate is pass@1, and that C2's repetition tolerance was fitted on natural language rather than
Lean.
