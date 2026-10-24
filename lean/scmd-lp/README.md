# scmd-lp — LeanDLLM's surface in LeanPrince2's Core

The surface needed to rebuild LeanDLLM in Lean, written in LeanPrince2's Core language
(`Core/Core.lean`, copied from `lean/LeanPrince2/` byte for byte). It states:
- every External the pipeline acts on;
- the Actuator that reaches each one, and its pre-launch guards;
- the Observable that reads it back;
- the Model that predicts it;
- the Link relating the two, which is always a premise and never an axiom;
- the Pressures that requirements become.

| library | what | imports |
|---|---|---|
| `Core` | LeanPrince2's trusted core (269 lines) plus the sandbox and human instances | prelude only |
| `Scmd` | geometry, tokenizer and decode, assembly, view, corpus v6b, verifier, metric store, score, pressures; the evidence links (`Scmd/Evidence/`) and the Mathlib-free proofs (`Scmd/Proofs/`) | Core, the v6b packages; a DIRECT `import Lean` only in `*/Observable.lean` |
| `ScmdReal` | the GPU actuator, modelled as **exact real arithmetic**: tensors, gen-1 architecture, DV (A6, `ScmdReal/Dv/`), objective, optimiser, sampler, the GPU External, the pipeline registry and the claim registers (`ScmdReal/Pipeline/{Claims,Evidence}.lean`); the Mathlib proofs (`ScmdReal/Proofs/`) | Mathlib |

**The GPU simplification** (maintainer, 2026-10-24, `RULINGS.md` R-LP-1): the PyTorch core is modelled over ℝ,
and floating-point error is neglected. The GPU link's tolerance is a parameter `ε`, instantiated at `ε = 0`. That
gives **two links per card**:
- **`GpuLinkIdeal`** (ε = 0) is a **permanent premise by ruling R-LP-2** of the transfer theorems and is never
  replayed. Replaying any real fp32 log against it would refute it, and refutation is sticky (`replay_head_refuted`).
  Its computed status is therefore `untested` (`Core.status []`), and it is on the premises register, not among the
  open claims.
- **`GpuLinkDiscrete`** compares only the discrete fields: exit codes, step counts, row names and refusals. It is
  computable and is what real logs are replayed against.

By ruling R-LP-2 this is **permanent**: precision control is LeanPTX/LeanML's objective, not this package's, and
`GpuLinkIdeal` stays a premise. The tree decoder's GPU link is the same premise (`ScmdReal.Tree.TreeGpuIdeal`).

**Corpus v6b** is integrated as Lean. The package requires the constitution (`scmd-spec`), `scmd-core`, `scmd-db`
and `scmd-check` from `/data/git/scmd-bench.git` @ `ed45d7f`. The corpus External's model state is the
checker's `Flat`, whose denotation is a constitution `Database`.

## Claims, evidence and premises (round 8, 2026-10-24)

Round 6 left 40 open `…Claim`s (#1–#40), each counted as one hard `.untested` in the headline. Each now sits on
exactly one register, carrying its declaration (a rename breaks the build); `Check.lean` checks the registers against
the environment:

| register | where | count | headline contribution |
|---|---|---|---|
| open — chain | `ScmdReal.Pipeline.chainClaims` | 4: #1 `BetaArticlesClaim`, #4 `RefusalTallyClaim`, #15 `StepCouplingClaim`, #23 `CampaignIsObservedClaim` | one `.untested` each, every arm |
| open — A4 lane | `ScmdReal.Tree.laneClaims` | 5: #25 `EstimatorClaim`, #32 `TtLink`, and the **v6** obligations of #30 `Sidecar.SidecarLink`, #31 `GoldControl.GoldLink`, #26 `Sampler.GrammarContractClaim` | one `.untested` each (A4) |
| open — off chain | `ScmdReal.Pipeline.offChainClaims` | 3: `VerifyWriteObservedClaim`, `ControlsObservedClaim` (#23's sub-claims), `Gpu.DvStreamIsSourceClaim` (A6's data path; A6's launch is refused today) | none |
| evidenced | `ScmdReal.Pipeline.Evidence.{chainEvidence, populationEvidence, depsRemovedEvidence, laneEvidence}` | 14 + 1 + 1 + 3 = 19 | the link's **computed** status, `Core.status (Core.replay …)` of its log in `Logs.ev`: the chain's for every arm; #13's for A0/A1 only (`.untested` for A1b/A8, outside its domain); #34's for a `deps_removed` draw; the three v5e tree links (`Evidence.Tree.GrammarLink`, `SidecarLinkV5e`, `GoldLinkV5e`) for **no** arm |
| closed | `ScmdReal.Pipeline.closedClaims` | 14: #8, #14, #16 (computable setup), #20 (R-LP-3), #24, #28 and its prefix form `TreeArNoPeekPrefixClaim`, #33, #35, #36, #37 (no premise), #38, #39, #27″ `BudgetSoundWfClaim` | none |
| refuted | `ScmdReal.Pipeline.refutedClaims` | 2: #27 `BudgetSoundClaim` → #27′ `BudgetSoundInvClaim` (`Proofs.budgetSoundInv_false`: `commit`'s `revealed.set` is a no-op on a short array) → #27″ `BudgetSoundWfClaim` (adds `Row.Wf`, PROVED) | none |
| **premises** | `ScmdReal.Pipeline.premises` (`chainPremises`, `ScmdReal.Tree.lanePremises`) | 3, each citing its `Scmd.Pressures.PremiseBasis` | `Core.status []` = `untested` per premise on the chain (`GpuLinkIdeal`; and `TreeGpuIdeal` for A4) |

The premises and their exact sources (`ruling` is the basis's `text`; the human observations are in
`Scmd/Pressures/Rulings.lean`, each carrying the sha256 of the quoted `RULINGS.md` block):

| premise | basis | source |
|---|---|---|
| `ScmdReal.Gpu.GpuLinkIdeal` | `gpuIdealBasis` (`Rulings.lean:402`), a RULING | `RULINGS.md` R-LP-1 ("neglecting the float point arithmetic error") and R-LP-2 ("Keep gpu approximation as perfect arithmetic from now. …", block sha256 `5ec0cd07…21bc`); also carries the transcription's fidelity, reviewed against `file:line`, not ruled |
| `ScmdReal.Tree.TreeGpuIdeal` | `treeGpuIdealBasis` (`Rulings.lean:409`), a RULING | R-LP-2 plus R-LP-3's confirmation "Yes, same ruling" (block sha256 `4338b9e8…d4d3`); also carries `decode_tree`'s transcription fidelity |
| `Scmd.Score.External.Sha256CollisionResistant` | `sha256Basis` (`Rulings.lean:416`), a STANDARD, not a ruling | FIPS 180-4; `DrawDigestFaithful`/`VerdictDigestFaithful` are DERIVED from it (`drawDigestFaithful_of_cr`, `verdictDigestFaithful_of_cr`); used only under the open #23 |

**Round 9 (2026-10-24)** moved no register (12 open, 19 evidenced, 14 closed, 2 refuted, 3 premises). It pinned
the #20 model's Python to a commit (`v6/wp-o-s50pkg @ 590cf20`, checked by `tools/check-pins.sh`). It made the
scorer's draw lookup base-aware, as `verdict_of` is (`Scmd.Score.External.lookup3`, `drawRefused`, `twoBase_lookup`):
flat and code-tree records both carry `base`, and only a base-less record is refused where two BASEs disagree. It
replayed the guard the verifier model reads, `textGuardU`, two-sided at Python's own classes on #22's log
(`Scmd.Evidence.DiffTextGuardU`, `Smoke/DiffTextGuardU.lean`; reported beside #22, folded into no register). The
bridge's report-only `eval.s50_bridge_reference_rule` row is not modelled (the model predicts no row for it).

Round 7's `FloatIeeePremise` is now a **theorem** (`Scmd.Pressures.floatIeee`, from Lean v4.34.0's logical `Float`
model), so #37 is closed with no premise (`ptrNotBlind_tolerant_holds`). Round 6's 40 =
4 + 5 open + 16 evidenced + 12 closed + 1 refuted + 2 merged into `TreeGpuIdeal` (`Pipeline.census`).

**#16** is closed for the COMPUTABLE discrete setup: `Params.dsetup := Gpu.Discrete.dsetupComputable P.setup
P.deciders`, and `Params.agrees` is `Gpu.Discrete.Proofs.agreesComputable` for every setup and deciders value (a
registry instance owes `Params.deciders`: sound tests for `Matches` and `batches`, an exact one for `0 < Σ den`). So
`GpuLinkDiscrete` is computable, as the two-link design needs.

**#11 `StepTokensClaim` is corroborated.** Round 7 refuted it: the model priced a step densely (`Trainer._log`). The
model now prices step `t + 1` from the canvases it drained (`Scmd.Assembly.External.priceDec`, `run.py:2483-2547`;
step 1 also drains the in-loop eval design's 7 chunks, `step1_price`), and the same 300 micro-v6 rows corroborate
it (`Scmd.Evidence.StepTokens.log20261024_all_corroborating`, `log20261024_status`); the round-7 dense model is kept
and stays refuted on them (`denseLog_refuted`). The canvases come from `tools/evidence/step_canvases.py` (dump
`/data/scmd/scratch/v6/lp-evidence/step_canvases.json`, sha256 `b41c008c…79c3`).

**Evidence logs.** The Lean-literal replays (#2, #3, #5, #6, #7, #11, #26, #30, #31) are `EvLogs`' defaults, so the
kernel computes their statuses (`Evidence.literal_statuses_now`): **all nine corroborated** (#26/#30/#31 on their
v5e domains). The disk replays (#9, #10, #12, #13, #17, #18, #19, #21, #22, #34; under
`/data/scmd/scratch/lp2-evidence/`) cannot be read by the kernel: their `EvLogs` default is no log, so in `logsNow`
their status is `untested` by computation (`Evidence.disk_statuses_now`); the Smoke readers compute it from the files.
No evidence status refutes today (`Evidence.evidenceStatuses_now`).

**The headline** (`ScmdReal.Pipeline`):
- `headline_open_now`: **today the gen-1 S50 headline is exactly `open`** (at a corpus model state the 2026-10-24
  observations corroborate and where the D-B5 parity holds) — round 7's `headline_failed_now` no longer holds, and is
  removed;
- `headline_open_or_failed`, `headline_capped_by_premise`: at ANY logs it is never `kernel` and never `evidence` —
  **permanently**, because `GpuLinkIdeal` is a premise of every arm's chain (R-LP-2);
- `headline_open_of_ev`: with any evidence logs that refute nothing, it stays exactly `open`;
- `headline_open_reasons`: what holds it at `open` — the GPU-ideal premise (permanent), the four open chain claims,
  for A4 the lane's five open claims (its v6 sidecar obligations among them, `a4_v6_obligations_open`) and
  `TreeGpuIdeal`, #13 for A8 (`gen1_population_per_arm`), the five pending confirmations, and the uncovered or
  unreplayed uses;
- under the FIXED WP-O draft the A0 and A8 hand-offs hold at train → score (`gen1_beta_ok`, `a8_handoff_score_fails`:
  every boundary but the provenance); the 47b70ba draft's obstruction is kept as history
  (`no_cert_under_draft_47b70ba`).

## Pins

- Lean `v4.34.0`
- Mathlib `5ed2965` (the v4.34.0 tag; the same pin as v6b and the v6a corpus)
- scmd-bench `ed45d7f`
- source of the Python being formalised: this worktree, `v6/gen1` @ `47b70ba` (unmarked `src:` lines), and for every
  line marked **[wp-o]** — the S50 citation check (#20, R-LP-3), the BASE digest and the base-aware verdict lookup, the
  accept-rule and tree-control refusals, the sidecars, the fixed S50 draft — **`v6/wp-o-s50pkg @ 590cf20`**
  (`Scmd.Verify.wpoCommit`, in `~/LeanDLLM-s50pkg`; `54135c7` above it is doc-only), file:line AT that commit

`tools/check-pins.sh` checks:
- Core byte identity;
- the toolchain;
- every dependency revision;
- a sample of the `@mirror` constants against the Python: 9 `Geometry` numbers and 3 identity strings (tokenizer
  id, view id, trainable count). The other `@mirror` tags are transcriptions checked by review, not by script;
- the [wp-o] pin: `git -C ~/LeanDLLM-s50pkg cat-file -e 590cf20` (override the checkout with `SCMD_S50PKG`), the
  sha256 AT that commit of `scmd/lean/v5e_verify.py`, `scmd/eval/v5e_score.py` and the S50 draft
  (`Scmd.Verify.wpoVerifySha256`, `wpoScoreSha256`, `wpoDraftSha256`), and that each Python name the [wp-o] notes cite
  (`citation_verdict`, `cites_outside_base`, `verdict_of`, `VerdictMap.lookup`, `base_fields`, `tree_record`,
  `verdict_rule`, `load_bridge_reference`, … 66 anchors) is defined at the cited line AT that commit.

## Build and check

On node1 (shared with live jobs) run everything at `nice -n 10`, with at most 4 workers and 16 GB per process.

```
lake exe cache get                       # Mathlib oleans
nice -n 10 lake build                    # Core, Scmd, ScmdReal (+ the v6b packages): 9,075 jobs
lake env lean Check.lean                 # #print axioms of every theorem, then the register check
tools/check-pins.sh
```

`ScmdReal.Gpu.ObservableHeavy` holds three `decide +kernel` checks of the example control bundle
(`readRaw_exampleControl`, `replay_discrete_control`, `replay_discrete_control_gold_refutes`). Each needs more than
16 GB to kernel-check, so no library root imports it. Build it explicitly where that is allowed:
`systemd-run --user --scope -p MemoryMax=40G nice -n 10 lake build ScmdReal.Gpu.ObservableHeavy`. **Built
2026-10-24 (round 8) on node1: 255 s, peak RSS 32.2 GB, EXIT 0; all three depend on the standard three axioms only.**

**Readers.** Run `lake env lean --run Smoke/<reader>.lean [args]`; each exits 1 on any mismatch.

| reader | what it re-derives |
|---|---|
| `Corpus.lean` | both releases, the v6b certificate, D-B5 parity, a gen-1 run |
| `Readbacks.lean` | every recorded read-back behind a corroborated registry status (36 checks) |
| `Evidence.lean [harness…]` | the Lean-literal evidence logs, from the bytes: `trainRows` (#7), `stepTokens` (#11: corroborated from the drained canvases; the dense model refuted), `hashes` (#2/#3, scripts re-run), `universeRule` (#6), `slotLayout` (#5), `sidecar` (#30), `gold` (#31), `grammar` (#26); the default run re-runs `grammar_table.py`, `train_rows.py`, `universe_rule.py`, `slot_layout.py` (`SCMD_EVIDENCE_FULL=1` adds the stride-5 grammar check) |
| `DiffTextGuard.lean [LOG]` | #22 over `textguard/obs.tsv` (2,694,712 texts, ~30 min); given `dense/names.tsv`, #21's name scan |
| `DiffTextGuardU.lean [LOG] [TABLE]` | #22's uclass instance, two-sided, over the same log at Python's classes (`textguard/uclass.tsv`, from `tools/evidence/uclass_table.py`; ~40 min) |
| `DiffDense.lean [LOG]` | #21 over `dense/inversion.tsv` (30,000 candidates) |
| `DiffBuckets.lean [DIR]` | #9 over `buckets/` (1,104,438 keys, 2 epochs) |
| `DiffAssembly.lean [DUMP] [SHARD]` | #12, #17, #19 over `assembly/dump.tsv`, inputs re-decoded from the shard |
| `DiffCheckpoint.lean [DUMP]` | #10 over `checkpoint/dump.tsv` (39 checkpoints) |
| `DiffPopulation.lean [DUMP]` | #13 over `checkpoint/dump.tsv` (A0 and A1, epochs 0–1) |
| `DiffDecode.lean [DUMP]` | #18 over `decode/dump.tsv` (3,300 decodes) |
| `DiffDepsRemoved.lean [DUMP]` | #34 over `deps_removed/dump.tsv` (300 rows) |

The Diff readers' logs are under `/data/scmd/scratch/lp2-evidence/`, `Evidence.lean`'s under
`/data/scmd/scratch/v6/lp-evidence/`. `Scmd/Evidence/DiffRegistry.lean` records each log's sha256 at the run.

Rules:
- no `sorry`, `axiom`, `native_decide`, `partial`, `unsafe`, `opaque`, `extern` or `implemented_by`, and
  `autoImplicit` is false;
- a claim not yet proved or replayed is a named `…Claim : Prop` on an open register; a premise (never replayed, by
  ruling) is on the premises register, never on a claim list;
- every theorem depends on at most the standard three (`propext`, `Classical.choice`, `Quot.sound`); `Core`'s on
  `propext` at most. `Check.lean` is generated from the environment and lists every source theorem (**1,364** on
  2026-10-24 after round 9: 119 on no axiom, 181 on `propext`, 5 on `Quot.sound`, 154 on `propext, Quot.sound`,
  905 on all three; then `claims: 12 open, 19 evidenced, 14 closed, 2 refuted; premises: 3`; `ObservableHeavy`'s 3,
  outside the roots, are on all three as well).
  `Classical.choice` enters the pure `Scmd` lemmas through `simp`/`omega`/`decide`, so "propext only" is not claimed
  of them);
- **the import rule is about direct imports.** In `Scmd/`, only files named `Observable.lean` write `import Lean`,
  and nothing imports Mathlib. It is not a closure property: `ScmdReal` imports Mathlib, which transitively imports
  Lean's metaprogramming, and `ScmdReal/Pipeline.lean` (not an Observable) registers the Observables, so it
  transitively imports `Lean.Data.Json` and leansqlite, whose `SQLite/FFI.lean` carries `@[extern]`. The trusted
  base is therefore the kernel, the `read` fields, Mathlib, Lean's JSON parser and leansqlite's FFI (reached only by
  the IO helper `Scmd.Store.Observable.sqliteSteps`, never by a `read`). The configuration channels' parser
  (`ScmdReal/Pipeline/Observable.lean`) imports no Lean at all.

`doc/lean-surface-2026-10-24.md` maps every declaration to the Python `file:line` it mirrors, and keeps the
register of idealisations.
