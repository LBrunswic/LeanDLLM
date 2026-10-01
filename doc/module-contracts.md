# Module contracts: the six modules, their interfaces, contracts and protocols

**2026-09-30, node1. Report-only.** Nothing gated moves:
- `git diff config/gates.toml` over this work is empty;
- no `SCOREBOARD.md` row moves;
- no stage report is re-emitted.

Nothing here fixes anything either. Every defect this pass found is recorded in §6 with its evidence, and routing each one is the maintainer's call.

**Updated 2026-10-01, node1**, against corpus_v5d's two unmerged branches: LeanDLLM's
`corpus/v5d-view` at `535f8b0` and scmd-bench's `v5d/reader-refs` at `adbe6e2`. Still report-only.
What moved:
- Amendment row 7 is adopted on `corpus/v5d-view` (`97ce141`) and built there. `MC.SRC.11` is no
  longer planned.
- The builder's roundtrip leaves a premise real where a proof needs its body (`6755c9d`).
  `MC.SRC.02` and `release_sufficient` now say so, through `Kernel.SufficientHypKeeping`.
- A v5d view's BASE is read from the text, so a view carries the gold oracle's evidence, not the
  release's: new clause `MC.SRC.12`.
- Article 4 is built in v5d. Six constitution clauses gain a `corpus/v5d-view` state (§5).
- One finding is new, CF-34. CF-01, CF-02, CF-03 and CF-33 move (§6).

**Read this if** you are about to change a seam between two modules. That means a tokenizer, a shard, a model tier, a checkpoint, a sampler or an evaluation protocol. It also means wiring scmd-bench-v2's releases into LeanDLLM.

**What this is.** It clarifies the contracts between the six modules the maintainer named on 2026-09-30:
- the scmd-bench-v2 dataset builder;
- the tokenizer;
- the architecture;
- training;
- the sampler;
- evaluation.

It also covers the three layers they cross through: M0's identity layer, M2's shard, and M1's verifier. It is written one section per boundary.

Its formal twin is `spec/SCMDContracts.lean`, core Lean 4 with no imports. Every contract clause below is a Lean declaration with a clause id, `MC.<AREA>.<NN>`, and the theorems with content are proved there. The two files are coupled by the clause ids and by the finding ids, `CF-NN`, defined in §6.

**What this is not: a proof about the Python.** The Lean file proves things about its own model of each contract. What ties a clause to the code is its tags:

| tag | what it names |
|---|---|
| `@enforced` | a function or a test |
| `@gate` | a `gates.toml` key |
| `@measured` | a report measurement |
| `@order` | a call order checked against the function's AST |

`tools/spec_contracts.py` resolves every tag against this tree on each unit run.

**Authority.**
- `config/gates.toml` wins on thresholds.
- `reports/gaps/*.json` wins on gap states.
- The code wins on what is true. A clause the code breaks is tagged `@violated CF-NN` and is never rewritten to match.
- The clause register, `doc/module-contracts-register.md`, is **generated** from the Lean file by `make spec-register`. Do not edit it by hand.

**How it is kept honest.**
- **The unit test, `tests/unit/test_spec_contracts.py`.** It checks that:
  - every tag resolves;
  - every mirrored constant equals `scmd.common.schemas`;
  - the register regenerates byte for byte;
  - every finding in §6 is cited by a clause.

  Its freshness probes fail when a mechanically checkable finding gets fixed, so the register moves with the code. Its negative controls show each check can fail.
- **The lean-tier test, `tests/integration/test_int_lean_spec_contracts.py`.**
  - It elaborates the spec through M1's REPL session and requires zero messages.
  - It audits every theorem's axioms: only `propext`, `Classical.choice` and `Quot.sound` are allowed.
  - It checks that `Lean.versionString` is the pinned 4.31.0.
- **`make spec-check`** runs both.
- **The certification dashboard, `doc/module-contracts.html`.** The unit test proves each citation
  still *exists*; certification proves the evidence still *holds*.
  - `make certify-contracts` runs every test the clauses cite, plus both files above, in one
    pytest session (`CERT_TIERS`, default `unit,cpu,lean`). It reads the measurement row behind
    each `@gate` and `@measured` tag from its committed stage report, and re-checks each `@order`.
    It writes `reports/contracts/certification.json` (host, commit, tiers, every outcome) and the
    page.
  - Each clause gets one level: **failing**, **violated**, **certified**, **partial**, **not run**,
    **not in tree** or **unchecked**. The first rule that applies wins. The rules are at the top of
    `tools/contracts_dashboard.py`, and the page repeats them.
  - `make contracts-dashboard` re-renders the page from the spec, this doc and the last record,
    without re-running anything. The page reads no clock, so
    `tests/unit/test_contracts_dashboard.py` can require the committed page to equal a fresh
    render. The same test re-derives every level in the record from its own evidence rows.

---

## 1 · The map

| module | code | owns | must not | consumes | produces |
|---|---|---|---|---|---|
| **builder** | `~/scmd-bench-v2`: `scmdb/`, `reader/scmdb_reader.py`, `lean/scmd-export` | constants, the hash-consed λ-term DAG, rows with their premises, roles, `database_id`; the kernel roundtrip | — (separate repo, Lean v4.33.1) | a compiled workspace's `.olean`s, through `lake exe scmd-export` | a release directory keyed by `database_id`. **Nothing on LeanDLLM's main consumes one (CF-01).** `corpus/v5d-view` vendors its reader and builds views of one (`MC.SRC.11`). |
| **M0** `scmd.common` | `schemas.py`, `ids.py`, `paths.py` | frozen constants, schema majors, content-addressed ids | anything heavy: `import scmd` works on a bare interpreter | — | the identity every artifact carries |
| **M1** `scmd.lean` | `corpus.py`, `deps.py`, `verify.py`, `repl.py` | every `lake`/`lean`/REPL subprocess, extraction, the verifier | tokenisation, tensors, certificates | mathlib at `fabf563a`, candidate proofs | `records.jsonl`, `deps.jsonl`, verdicts |
| **M2** `scmd.data` | `build.py`, `shard.py`, `assemble.py`, `dataset.py`, `splits.py` | the shard schema, splits, distractors, per-epoch assembly, ablations | spawning Lean, importing torch | records, deps, the hypothesis bank, a tokenizer | the shard (manifest + `uint16` arrays), per-epoch batches |
| **M4** `scmd.tok` | `artifacts.py`, `codec.py`, `hf.py`, `pure.py`, `render.py`, `align.py` | artifacts, the layout codec, encode/decode, pointer rendering, alignment | deciding *what* text is tokenised (M2's call) | text | ids; rendered proof text |
| **M3** `scmd.model` | `scmd.py`, `encoder.py`, `heads.py`, `noise.py`, `objective.py` | every `nn.Module`, the objectives | importing M1 | batches | scores over `V + K`, loss terms |
| **sampler** | `model/sample.py`, `model/repair.py` | turning scores into a proof; repair's re-masking | calling Lean (`verify_fn` is injected) | a model, a batch | ids over `V + K` |
| **M5** `scmd.train` | `run.py`, `loop.py`, `ckpt.py`, `metrics.py`, `daemon.py` | the run lifecycle, step order, checkpoints, the metric store | importing M1 (and M7: CF-20) | a config, a shard, a model | checkpoints, store rows |
| **M7** `scmd.eval` | `harness.py`, `passk.py`, `smoke.py` | pass@k, the harness, ablations, gate machinery | spawning Lean | a checkpoint, a sampler, target specs | verdicts, pass@k payloads |

**What crosses on main, and what row 7 adds on `corpus/v5d-view`:**

```
TODAY (main)
  mathlib ─M1 extract─▶ records.jsonl + deps.jsonl ─M2 build─▶ shard (tokenizer_id, corpus_id)
     shard ─M2 assemble (per epoch)─▶ batch ─M5 run_step─▶ M3 model ─▶ checkpoint (EMA)
     checkpoint ─M7 harness─▶ sampler ─▶ ids ─M4 render (real names)─▶ M1 verify ─▶ pass@k

ROW 7 (adopted 2026-10-01 on corpus/v5d-view, 97ce141; not merged)
  workspace ─scmd-export (elab, render)─▶ scmdb/4 release (database_id, tokenizer-free)
     release ─vendored reader─▶ view shard + universe sidecar
                                (view_id = database_id ⊕ tokenizer ⊕ view spec ⊕ split spec ⊕ code)
     view ─▶ the same batch / train / sample path as today
     decoded gold ─M1 v5d_oracle─▶ scmd-bench's `scmdb rowcheck`, at the database's pin (MC.SRC.12)
     eval at the database's pin: not built (CF-03)
```

---

## 2 · The shared layer (M0): identity and versions

Four artifacts are each read by three or more modules: the shard, the run config, the metric
store and the checkpoint. Their schema majors are frozen: shard 2, config 2, metric 1,
checkpoint 1, plus report 2. They follow three rules:
- **Additive only within a major** (`MC.COM.02`, pinned by `schemas_golden.json`).
- **Readers refuse an unknown major**, with no best-effort path (`MC.COM.01`).
- **Every artifact is content-addressed** (`MC.COM.03`).

**The identity chain**

| id | what it hashes | who checks it |
|---|---|---|
| `database_id` (builder) | `{format, files, boundary}`, with no tokenizer | the builder's reader; on main nobody in LeanDLLM, and on `corpus/v5d-view` the view build, which refuses every other database |
| `tokenizer_id` | the artifact's bytes | the shard manifest, and `vocab_contract` at run start |
| `corpus_id` | the inputs below | `shard_identity`; the matched-pair rule |
| `shard_manifest_sha` | the manifest | the provenance row |
| `config_hash` | the resolved config | checkpoint `require_same_config` |
| `run_id` | `tier-arm-stamp-git8-cfg8` | the store |
| `view_id` (row 7, `corpus/v5d-view`) | `database_id`, tokenizer, the view spec (geometry included), the split spec's bytes, the view code and vendored reader | recorded in the view shard; no run compares it (CF-34) |

`corpus_id` folds the mathlib revision, the REPL commit, the ambient version, `tokenizer_id` and
the build config. Two inputs enter it only when present: the sources list and the REPL binary.

Because `corpus_id` folds `tokenizer_id`, the as-built corpus has no tokenizer-free identity. Row
7's split between `database_id` and `view_id` addresses exactly that (CF-33). It is adopted on
`corpus/v5d-view` and not merged.

**The matched-pair rule** (`MC.COM.04`, `MC.SYS.03`): two arms are compared only when they saw the
same tokenizer, corpus and shard, and agree on every field in `MATCHED_FIELDS`. Only M1 may spawn
Lean (`MC.COM.05`).

---

## 3 · The boundaries

### 3.1 Source → shard: one interface, two sources

The trainer depends on rows, each a TARGET, a BASE and a gold proof, and on one promise: **every
row is sufficient** (`MC.SRC.01`). The code means two different things by *sufficient*, and the
Lean file names both.

| | `Kernel.Sufficient` (`MC.KER.01`) | `Kernel.SufficientHyp` (`MC.KER.02`) |
|---|---|---|
| meaning | some proof checks in the full header environment and cites only BASE ∪ A | some proof checks with every BASE premise **reduced to an axiom of its type**, and cites only BASE ∪ A |
| who checks it | M1's verifier, on every candidate | scmd-bench-v2's roundtrip, on every row |
| relation | `hyp_implies_full`: Hyp ⇒ Full, by weakening | `cex_fullEnv_not_hyp`: Full ⇏ Hyp (a proof may unfold a premise's body) |

Whitepaper §3 v1.2 poses the hypothesis-style form, but the verifier elaborates real names in the
header environment (CF-31).

**A premise kept real.** Since `6755c9d` the roundtrip checks a row the all-axiom check refuses
again: first with each single premise left real, then with all of them. It records the premises
that suffice as the row's `transparent` set. The case that needs it is a proof by well-founded
recursion: `Acc.rec` computes only on a real `Acc.intro`.
- On the compliance subset it is 1 row of 8,355, `PFun.fixInduction_spec`.
- `Kernel.SufficientHypKeeping` is that notion. `keeping_nil_iff` shows `SufficientHyp` is its
  case with nothing kept.
- `cex_transparent` shows the keeping is needed: on the toy checker, the one row
  `cex_fullEnv_not_hyp` refuses is certified once its premise is kept.

There are two sources, and a view of the first, and they promise different things:

| | **scmdb release** (the builder) | **v5d view of a release** (`corpus/v5d-view`) | **as-built** (M1 records → M2 shard) |
|---|---|---|---|
| sufficiency evidence | the kernel roundtrip on every row, with the premises axiomatised save its `transparent` ones (`MC.SRC.02`), plus the premise partition (`MC.SRC.03`) | the gold oracle: Lean checks the decoded gold against the decoded target at the database's pin, and every constant the text denotes is at a reference token (`MC.SRC.12`). 5,172 of 5,172 rows of the compliance subset's ms16k view | the S3 gold oracle, 1.000 on a 200-target fixture (`MC.SRC.09`), plus a count check (`MC.SRC.08`) |
| what the theorems buy | `release_sufficient`: for any view that covers a row's premises (`MC.SRC.04`), the hypothesis-style notion keeping its `transparent` premises real, and the verifier's. `release_sufficient_hyp`: exactly `SufficientHyp` for a row that keeps none | `view_sufficient_of_oracle`: the verifier's notion, with the surplus (what the term reaches with no written name) counted as ambient. `cex_view_surplus`: an empty BASE can pass, so the view does not inherit `release_sufficient` | `records_sufficient_of_oracle`: sufficiency rests on the oracle hypothesis. `cex_bookkeeping`: the count check alone buys nothing |
| release rule | validate ∧ roundtrip ∧ constitutional, and a release is never overwritten (`MC.SRC.05`, `MC.SRC.06`) | the view build refuses every database but its pinned one (`MC.SRC.11`) | `shard.sufficiency_frac`, gated at `S8b.thresholds.sufficiency_frac` |
| identity | `database_id`, tokenizer-free | `view_id` | `corpus_id`, which folds the tokenizer |
| Lean pin | v4.33.1 (CF-03) | v4.33.1, through scmd-bench's `scmdb rowcheck` (CF-03) | v4.31.0 |
| reaches LeanDLLM main | **no** (CF-01) | **no**: an unmerged branch | yes |

**Why a view is not covered by its release's theorem.** A view's BASE is the text's depth-1 set:
every constant a denoting reference span of the statement or proof names. A premise the kernel
term reaches with no written name is not in it. Examples are an instance, or a lemma `simp` found
by itself. Article 3's term half reports that surplus and does not require it, so `ViewCovers`
fails for such a row. Its sufficiency is then the oracle's, measured on the population the oracle
ran over. It is not the kernel's, which holds for every row.

**Open findings on this seam.**
- CF-04: a missing deps record passes the count check as 0 = 0.
- CF-05: the shard is not self-contained, and its deps are keyed by name.
- CF-02: the builder's `FORMAT.md` lags its code on main. The v5d branch's half is fixed.
- CF-34: row 7's run half is not built. A run records a view shard's `view_id` and compares nothing
  against it.

The constitution binds every source; see §5.

### 3.2 Tokenizer ↔ shard

- **Output space.** The output space is `V + K` ids. The eight specials are ids 0–7 inside `V`,
  and no vocabulary holds a pointer token (`MC.ALP.01`, `MC.TOK.01`). A pointer to slot `k` is
  `V + k` (`scmd.tok.render.pointer_id`).
- **Round trip.**
  - `decode(encode(s)) = s` holds for admissible `s` (`MC.TOK.02`).
  - The codec refuses marker characters and any whitespace but `' '` and `'\n'` (`MC.TOK.03`).
  - `codec_roundtrip_iff` proves the round trip holds exactly on admissible text: GAP-TOK-001's
    lesson that no decoder can buy back a lossy encode.
- **Two implementations** (HF, pure) must agree id for id (`MC.TOK.04`). They disagree on literal
  special spellings: run on `"exact <mask>"`, pure gives `[1674, 1633, 6650, 84, 39]` and HF
  gives `[1674, 947, 1]` (CF-10). Parity is untested on two artifacts (CF-11).
- **Identity.** The shard records `tokenizer_id` (`MC.TOK.05`). ms32k extends ms16k id for id
  (`MC.TOK.06`), so an ms16k shard's words decode under ms32k, but its pointers must still be read
  at ms16k's offset.
- **Rendering.** `render_proof` maps `V + k` to the **real** name in slot `k` and raises
  `PointerError` past the end of BASE (`MC.TOK.08`).
- **Imports.** M4 must not import M1 (`MC.TOK.07`); it does, inside two functions of `align.py`
  (CF-09).

### 3.3 Shard → train

**The batch**, as `collate` builds it. `torch_collate` promotes every integer array to `int64`
(`MC.SHD.09`).

| key | shape | dtype on disk / collate → torch |
|---|---|---|
| `target` | `(B, 128)` | int32 → int64 |
| `target_mask` | `(B, 128)` | bool |
| `proof` | `(B, 384)`; a pointer is `V + slot` | int32 → int64 |
| `proof_mask` | `(B, 384)` | bool |
| `premise` | `(B, 64, 80)` | int32 → int64 |
| `premise_len` | `(B, 64)` | int32 → int64 |
| `premise_mask` | `(B, 64)` | bool |
| `k` | `(B,)` | int32 (dropped by `ShardSource`) |
| optional | `spans`, `slot_adj`, `slot_sig` | — |

- **Vocabulary contract** (`MC.SHD.02`, GAP-RUNS-016). The shard's `tokenizer_id` must equal the
  run's, and the shard's `V` must be the model's pointer offset. It is checked **before the GPU
  lease** (`check_shard_vocab_contract`) and by every consumer.
  - `vocab_contract_iff` proves that reading every pointer label back as its own slot is exactly
    `V_shard = V_model`.
  - `gap_runs_016_main150m` instantiates the incident: at 16,384 / 32,768 / 64, all 64 pointer
    labels read as words.
  - `vocab_conjuncts_independent` shows neither half of the check is redundant.
- **Geometry** (`MC.SHD.01`). A shard is read only at this checkout's geometry, and at the model
  tier's. Nothing compares the tier's with the shard's (CF-08).
- **Labels.**
  - On disk a label is dependency-indexed, `V + j` (`MC.SHD.03`). Assembly re-points it to
    `V + slotOf j` (`MC.SHD.04`).
  - `repoint_render` and `repoint_injective` prove the rendered proof is preserved and nothing is
    lost.
  - The uint16 check guards `V + K_MAX` while disk labels reach `V + D_MAX` (CF-07).
- **Per-epoch arity** (`MC.SHD.05`). `K` is drawn and then raised, never truncated:
  - `raiseK_covers`: the gold premises always fit.
  - `raiseK_defined`: the rule always yields a `K` when there are at most 64 gold premises.
  - `raiseK_within_kMax`: a batch M2 builds never exceeds `K_MAX`, which discharges CF-14 for those
    batches only.
- **Slots and names.** Slots are dealt injectively and uniformly (`MC.SHD.06`). Names are a pure
  function of `(corpus_seed, example_id)` (`MC.SHD.07`). Epochs are pure (`MC.SHD.08`).
- **Splits** (`MC.SHD.10`, `MC.SHD.11`). The trainable set is the train side of **every** split,
  and leakage and near-duplicates are gated.

### 3.4 Arch ↔ train

- **Construction.** `build(tier, *, causal)` builds the model. The matched AR arm differs in
  `causal` only (`MC.ARC.02`), and the output width is `V + k_max` (`MC.ARC.01`).
- **The forward pass** (`Arch.Forward`):
  - `encode(target (B,Lt), premise (B,K,Lp), masks)` gives memory `(B, Lt+K·Lp, d)`;
  - `decode(enc, y (B,T≤Ly))` gives scores `(B, T, V+K)`.

  The model is not time-conditioned: `t` only weights the loss.
- **`K` is a shape of the input, never of a weight** (`MC.ARC.03`: `k_axis_params = 0`). It is a
  report row, not a gate key (CF-17).
- **Objective** (`MC.ARC.10`): the MDLM NELBO with a `1/t` weight, TARGET and BASE never corrupted,
  and optional tactic-granular masking.
- **Open findings on this seam.**
  - `MATCHED_FIELDS` misses `dropout_dec`, `p_tac` and `k_choices` (CF-13, `MC.ARC.06`).
  - Batch `K ≤ k_max` is unchecked (CF-14, `MC.ARC.07`).
  - The `p_tac` defaults disagree (CF-15, `MC.ARC.08`).
  - M3 ↛ M2/M4 is prose only (CF-16, `MC.ARC.09`).

### 3.5 Train → sampler and eval: the checkpoint

- **The checkpoint.** A stem `step_%08d` has three parts:
  - `.pt`: `model/*`, `ema/*` in float64, and `opt/*`.
  - `.meta.json`: the schema, step, epoch, `data_position`, `rng`, `config_resolved`,
    `config_hash`, and the EMA decay and update count.
  - `.done`: the sha256 of the `.pt`, written last.

  A checkpoint is valid only when all three agree (`MC.TRN.03`). Eval takes the architecture from
  the weights and samples inside the EMA weights (`MC.TRN.09`).
- **The run lifecycle** (`MC.TRN.01`). The vocabulary check precedes the lease on every trace
  (`vocab_checked_before_lease`). The `@order` tag checks the code keeps
  `resolve_device < check_shard_vocab_contract < acquire < build_provenance < open_run`.
- **Provenance** is complete and immutable, and a gate run needs a clean tree (`MC.TRN.02`).
- **The step order** (`MC.TRN.05`) is checked as
  `lr < zero_grad < _backward < grad_global_norm < clip_grads_ < opt.step < ema.update`.
  `ema_updates_eq_steps` is the invariant `run_step` asserts. The pointer guard refuses fifty
  zero-gold steps (`MC.TRN.06`).
- **Bitwise resume** (`MC.TRN.04`).
  - `resume_exact_of_complete`: a snapshot that captures the whole state resumes bitwise.
  - `resume_breaks_when_snapshot_drops_read_state`: dropping state the step reads breaks resume.
  - The real objective draws from a private generator the snapshot does not hold (CF-18), and the
    resume check ignores numpy's RNG (CF-21).
- **Further findings.** `at_step_zero` never fires (CF-19, `MC.TRN.07`). M5 imports M7 against its
  own prose (CF-20, `MC.TRN.08`).

### 3.6 Arch ↔ sampler

- **Calls.** The sampler encodes once and decodes each step.
- **The output constraint** (`MC.ARC.05`). `<mask>` and every absent slot get `−∞`. The sampler
  relies on this and checks neither itself (CF-24).
- **Equivariance** (`MC.ARC.04`) is structural.
  - `shuffle_invariant` proves that an equivariant model and an equivariant decoding rule render
    the same proof under a BASE shuffle. That makes §9's shuffle ablation a tautology for SCMD, up
    to floating point.
  - `cex_lowest_index_tiebreak` shows a lowest-index tie-break breaks the invariance. It is the
    formal form of the bf16 argmax caveat.
- **Carry-over and termination** (`MC.SMP.01`). `steps_le_length` bounds any chain by `Ly`.
- **Quota schedule** (`MC.SMP.02`). `block_quota_completes`: the loop ends in exactly `S` steps,
  whatever the rounding.
- **No `<mask>` returned** (`MC.SMP.03`). `<pad>` is excluded from ranking (`MC.SMP.04`, R10).
- **AR is one unmasking order** (`MC.SMP.07`, `arStep_is_step`), so every `Step` theorem covers the
  AR arm.
- **Frames** (`MC.SMP.08`). `framesOf_correct_iff`: `frames_of` is right exactly for positions not
  revealed at step 0, so it hides repair survivors and AR position 0 (CF-23).
- **Guidance** (`MC.SMP.09`) needs a caller-built unconditional batch, and none is ever built
  (CF-25).

### 3.7 Sampler → eval

- **Protocols** (`MC.EVL.01`). Refusals are taken at configuration time. The two shipped
  protocols are valid (`shipped_protocols_valid`), and a valid protocol never divides by zero
  (`valid_protocol_denominator_pos`).
- **Temperature** (`MC.EVL.04`) must reach the sampler, or the sampler is refused. Tempered draws
  are seeded (`MC.SMP.06`); the repair rounds are not (CF-22).
- **Repair** (`MC.SMP.05`, claim C3). `repair_is_local` shows locality follows from carry-over
  alone.
- **Pipeline order** (`MC.EVL.05`, checked by `@order` in three functions): draw, then render with
  the real names, then verify, then repair.
- **pass@k** (`MC.EVL.02`, `MC.EVL.03`) is Codex's estimator with `n > k`, and the naive `n = k`
  estimate is a separate type.
  - `passAtK_none`: every draw failed gives 0.
  - `passAtK_sure`: fewer than `k` failures gives 1.
  - `fail_weight_antitone`: more successes never lower the estimate.
- **Findings.** pass@k never reaches the metric store (CF-26, `MC.EVL.06`). M7 imports M9 (CF-29,
  WR-112, `MC.EVL.07`).

### 3.8 Eval ↔ M1's verifier

- **Rendering.** The harness renders pointers with the **real** names (`MC.TOK.08`,
  `test_the_pointer_renders_the_real_name_not_the_one_the_model_read`).
- **Verification**, in order:
  1. Stage 1 in Python may only reject what it can justify (`MC.VER.03`).
  2. Elaboration in the target's header environment (`MC.KER.01`).
  3. `#print axioms` against `AMBIENT_V1.axioms` (`MC.VER.01`).
  4. Stage-2 admissibility.
- **The verdict** (`MC.VER.02`) is `verified = admissible ∧ correct ∧ axioms_ok`.
  - `verified_iff` spells out every disjunct.
  - `cex_fail_open` shows that a candidate whose axioms were never inspected still verifies
    (CF-27).
- **Two further findings.**
  - There are three definitions of `A`, where Article 8 demands one (CF-30, `MC.CON.09`).
  - The substrate the verifier elaborates is not §3 v1.2's (CF-31, `MC.KER.02`).

### 3.9 The system

- **`Compatible`** (`MC.SYS.01`) holds when every identity agrees across the seams: tokenizer, `V`,
  `k_max`, and the corpus the checkpoint was trained on. It has two consequences:
  - `compatible_reads_pointers`: every pointer label the shard wrote is read back as its own slot.
  - `compatible_excludes_gap_runs_016`: no pointer label reads as a word.
- **`pipeline_pointer_sound`** (`MC.SYS.02`) is the three-way division of labour: the model's
  output constraint, a sampler that commits only supported tokens, and the renderer's real names.
  Together they mean the renderer never raises.

---

## 4 · Protocols

Each is a transition table; the Lean machines in brackets mirror them.

**Release** (`Source.release`, `Source.publish`)

| state | next | refused when |
|---|---|---|
| built | validated | the reader's `verify()` fails |
| validated | roundtripped | any row's kernel roundtrip fails |
| roundtripped | published at `<release_root>/<name>-<id16>` | not constitutional (the boundary is narrowed) |
| published | published (identical) | a different release exists at the path: never overwritten |

**Run lifecycle** (`Train.Next`)

| from | to | check made at that point |
|---|---|---|
| specChecked | deviceResolved | `RunSpec.check`, `resolve_device`, `check_host_allows`, `check_declared_card` |
| deviceResolved | vocabChecked | `check_shard_vocab_contract` |
| vocabChecked | leased | `GpuLease.acquire` (flock) |
| leased | provenanced | `build_provenance` → `shard_identity` (corpus inputs re-hashed) |
| provenanced | storeOpen | `open_run`: a gate run needs a clean tree; reopening needs identical provenance |
| storeOpen | fitting | data source (re-checks the contract), objective, supervisor |
| fitting | fitting | `run_step`, a checkpoint every `ckpt_interval` steps |
| fitting | finalized | `ExecStopPost` → `daemon.finalize` (first verdict wins) |
| any but finalized | failed | an exception in the handle |

**Optimizer step** (`Train.runStep`), in order: set the epoch if exhausted, then the LR from the
closed form, then zero the grads, then for each micro-batch take indices, compute the loss and
`backward`. Then scale by `1/Σdenom`, take the pre-clip norm, clip, run `opt.step`, and update the
EMA once.

**Sampling** (`Sampler.Step`, `Sampler.blockQuota`):
1. Start from an all-masked canvas, or from `y_init` in repair, and encode once.
2. For each step `s` in `1..S`:
   - decode;
   - carry over the resolved positions;
   - rank only the masked ones, with `<pad>` excluded;
   - take `quota(s)` of them (the last step takes the rest);
   - commit.
3. Fill any position still masked with its argmax.

**Repair** (`Sampler.remask`, `Sampler.RepairLocal`): verify, then locate the error position,
then re-mask its enclosing tactic span, then re-denoise, then verify again. There are at most four
rounds, and the positions outside the span stay bitwise.

**Evaluation** (`Eval.pipeline`):
1. Check the protocol.
2. For each draw: set the temperature, sample, render with the real names, then verify (stage 1,
   elaboration, axioms, stage 2).
3. Optionally repair, then record.
4. Compute pass@k with `n > k`.

---

## 5 · The constitution map

The corpus constitution lives on two unmerged branches:
- **`corpus/constitution`**: amendment rows 1–6 are in force, and row 7 is a draft (`2ad62f5`).
- **`corpus/v5d-view`**: it merged that branch and adopted row 7 on 2026-10-01 (`97ce141`), so rows
  1–7 are in force there.

Every article is a clause here, tagged `@branch corpus/constitution@44159e5`. Each article whose
state differs on the view branch also carries `@branch corpus/v5d-view@535f8b0`. A state is that
branch's own enforcement map, not a re-measurement.

| article | rule | clause | `corpus/constitution` | `corpus/v5d-view` (database, view) |
|---|---|---|---|---|
| 1 | a constant is one token: a BASE pointer or a declared-ambient token | `MC.CON.01` | live | live over the subset's database: the strict check is `xfail(strict)` on GAP-M2-036…038, and the view refuses those rows |
| 2 | `A` = syntax + exactly-named declared constants | `MC.CON.02` | live over the subset; violated by `AMBIENT_V1` (CF-30) | live over the subset's database, which declares the empty list |
| 3 | BASE ⊇ depth-1 boundary − `A` | `MC.CON.03` (source), `MC.CON.04` (term) | live / partial | as on the left; the view's BASE is the depth-1 set (`MC.SRC.12`) |
| 4 | canonical locals | `MC.CON.05` | deferred to v5d | **built**: live over the subset's database |
| 5 | every row-deciding input is in the spec and in `corpus_id` | `MC.CON.06` | partial | partial: the view build refuses a foreign database; a run compares no `view_id` (CF-34) |
| 6 | refuse, never default | `MC.CON.07` | partial; the as-built path defaults (CF-04) | as on the left |
| 7 | every row accounted for | `MC.CON.08` | partial | as on the left |
| 8 | one admissibility contract on both sides of training | `MC.CON.09` | not built; three `A`s (CF-30) | as on the left |
| 9 | rows keyed by position | `MC.CON.10` | live; deps keyed by name (CF-05) | as on the left; a database keys rows by declaration id, and a view's rows are positional (row 7) |
| 10 | every guard has a failing negative control | `MC.CON.11` | partial | as on the left, with NC-11…NC-15 added |
| 11 | every slot is true | `MC.CON.12` | not built | as on the left |
| 12 | a database of declarations; a training set is a view | `MC.CON.13` | not built in LeanDLLM | partial: built in scmdb/4 and in the view; its LeanDLLM tests are unwritten |
| 13 | no comment text in any stream or in the fit text | `MC.CON.14` | live over the subset; no `fit_text` record (CF-12) | live over the subset's database too; no `fit_text` record (CF-12) |
| row 7 | tokenizer-agnostic database + views | `MC.SRC.11` | draft | adopted; partial (CF-34) |

Four theorems carry content for the constitution:
- `art3_makes_art1_total`: Article 3 is exactly what makes Article 1's one-token rule total.
- `false_slot_trivializes`: Article 11(b). One false slot solves every target, which is why the
  near-miss tier was withdrawn.
- `closure_mono` and `depth1_sub_closure`: Article 12's depth-`k` closure is a query over the
  stored graph.

---

## 6 · Findings register

All 33 were re-checked at their `file:line` on 2026-09-30, at `72e7f7f`. CF-10 was checked by
running it; the rest by reading. "Suggested routing" is a suggestion only. On 2026-10-01, CF-01,
CF-02, CF-03 and CF-33 were re-read against corpus_v5d's branches (each row says what moved), and
CF-34 was added.

The categories:
- **GAP**: an entry in a gap ledger, with an `xfail(strict)` where the fix is testable. The ledger
  is coupled to a stage report, so filing one means re-emitting that report.
- **WR**: a finding for the next `WORK_REVIEW.md` edition.
- **doc**: a one-line prose fix.

| id | area | finding | evidence | checked | suggested routing |
|---|---|---|---|---|---|
| CF-01 | builder | Nothing from scmd-bench-v2 reaches LeanDLLM's main: no release exists (`/data/scmd-bench/releases` is absent), and the reader is not vendored | no occurrence of `scmdb`, `scmd-bench` or `database_id` under `scmd/`, `tools/`, `tests/` or `config/` | read; re-read 2026-10-01 | none until row 7 is ruled. **2026-10-01:** still true of main, and `/data/scmd-bench/releases` is still absent. On `corpus/v5d-view`, row 7 is ruled, the reader is vendored (`scmd/data/vendor/scmdb_reader.py`, pinned to scmd-bench `4c7f449`), and views are built from the compliance subset's releases (`cdba51ab…`, `43a60b63…`, in scratch). It now waits on that branch's merge |
| CF-02 | builder | `docs/FORMAT.md` is headed `scmdb/2` while the code writes `scmdb/3`; the v5d `FORMAT.md` header says `/4` and its body `/2` | `scmd-bench-v2/scmdb/stages/database.py:18` | read; re-read 2026-10-01 | doc (upstream). **2026-10-01:** main unchanged. On `v5d/reader-refs`, since `adbe6e2` the body's `database_id` formula hashes the format the database names. The rest of the body predates `/4`, and its preamble says so |
| CF-03 | builder | The two repos pin different Lean versions: builder v4.33.1 with mathlib db584cd6, LeanDLLM v4.31.0 with fabf563a | `lean/scmd-export/lean-toolchain`; `schemas.py:57-58` | read; re-read 2026-10-01 | decide before vendoring the reader. **2026-10-01:** decided on `corpus/v5d-view` for the view's gold oracle. `scmd.lean.v5d_oracle` (M1) spawns the builder checkout's `scmdb rowcheck`, so a view row is checked at its database's pin, v4.33.1. The harness's verifier is still M1's at v4.31.0, so pass@k for a model trained on a v5d view has no verifier at that pin |
| CF-04 | M2 | "Sufficiency 1.0" compares the slot count with the deps count. A missing deps record defaults to `()`, so a record-less row passes 0 = 0. Article 6's `--require-deps-record` is not on main | `scmd/data/build.py:428,644-657` | read | GAP |
| CF-05 | M2 | The shard is not self-contained: `ShardSource.from_host` reads records and deps live. Deps are keyed by declaration name, and the last duplicate wins (Article 9) | `scmd/train/run.py:1029`; `scmd/tok/corpus.py:148-156` | read | GAP |
| CF-06 | M2 | The `shard.py` docstring says "Shard schema v1"; `SHARD_SCHEMA = 2` | `scmd/data/shard.py:1` | read | doc |
| CF-07 | M2 | The uint16 guard checks `V + K_MAX`, but a disk label is `V + j` with `j < D_MAX = 208`; the bound holds, but the check is not the one the format needs | `scmd/data/shard.py:79` | read | WR |
| CF-08 | M2/M3 | Model-tier geometry is never compared with the shard's. `assert_current` compares the shard only with the frozen constants, and `PILOT_V5` has `lt = 384`, `ly = 1024`. Suspected, to be confirmed by a unit test | `shard.py:91-103`; `scmd/model/scmd.py:504` | read | GAP after confirming |
| CF-09 | M4 | M4 imports M1 inside functions, against its own prose; no test covers it | `scmd/tok/align.py:306,441-442`; `scmd/tok/complete.py:48` | read; freshness probe | WR |
| CF-10 | M4 | HF and pure disagree on literal special spellings: on `"exact <mask>"`, pure gives `[1674, 1633, 6650, 84, 39]` and HF gives `[1674, 947, 1]`. Both round-trip, and no fixture contains such a spelling | `scmd/tok/hf.py`, `scmd/tok/pure.py` | **run** | GAP |
| CF-11 | M4 | Id parity is untested for ms16ks and ms16kv4. The ms32k ⊃ ms16k test samples every 97th id, although the property holds on all of them | `tests/unit/test_tok_tokenizer.py:36`; `test_main150m_eval_prereg.py:175` | read | WR |
| CF-12 | M4 | No tokenizer card carries a `fit_text` record, which Article 13(a)2 requires | `scmd/tok/artifacts/*/CARD.json` | read | constitution work |
| CF-13 | M3 | `dropout_dec` is absent from `MATCHED_FIELDS`, though `scmd.py` says that list forbids varying it; `p_tac` and `k_choices` are absent too | `scmd/train/run.py:216-226`; `scmd/model/scmd.py:225-228` | read; freshness probe | GAP |
| CF-14 | M3 | Nothing checks that a batch's `K ≤ k_max`: `split_ptr_in_ids` clamps the slot | `scmd/model/heads.py:193` | read | WR |
| CF-15 | M3 | The `p_tac` default is 0.5 in the objective (`noise.P_TAC`) and 0.0 in `configs/base.toml` | `scmd/model/noise.py:89`; `configs/base.toml:97` | read | doc |
| CF-16 | M3 | M3 ↛ M2/M4 is prose only (it holds today). The fresh-interpreter probe imports 8 of the 12 model modules | `tests/unit/test_model_repair.py:147-151` | read | WR |
| CF-17 | M3 | Prose calls `k_axis_params` "[S9]'s invariant"; it is a report row, not a `gates.toml` key | `scmd/model/scmd.py:484`; `reports/S9-M3-model.json` | read | doc |
| CF-18 | M5 | Bitwise resume is probably not exact for the real objective: its private generator is outside `RngSnapshot`, and the gated probe draws from the global RNG instead | `scmd/model/objective.py:457`; `scmd/train/ckpt.py:134-201`; `scmd/train/cli.py:212-229` | read, not run | GAP (run the real-objective resume first) |
| CF-19 | M5 | `[eval].at_step_zero` never fires: `_maybe_eval` runs only after a completed step | `scmd/train/run.py:1656,1711` | read | WR |
| CF-20 | M5 | The M5→M7 prose contradicts itself: "never the other way" and "imported lazily where it is built"; `run.py` imports `scmd.eval.inloop` | `scmd/train/evalspec.py:3-10`; `scmd/train/run.py:~1962` | read | doc |
| CF-21 | M5 | The resume producer does not compare numpy's RNG. `ema.py:1` says the shadow is fp32; it is float64. `[S11]` still pins 2,848 steps per epoch | `scmd/train/cli.py:242-310`; `scmd/train/ema.py:1`; `config/gates.toml:2247` | read | doc |
| CF-22 | sampler | Repair rounds sample at `T = 0.7` with no generator, against the harness's no-unseeded-draws rule | `scmd/model/repair.py:306` | read | GAP (GAP-M7-005's family) |
| CF-23 | sampler | The two samplers disagree on `resolved_at`: ConfidenceSampler's 0 means "arrived resolved", ArSampler's is 0-indexed. `frames_of` reads 0 as never revealed, so it hides repair survivors and AR position 0. Which consumers are affected is not yet confirmed | `scmd/model/sample.py:372,933`; `scmd/db/frames.py:59` | read | WR after confirming |
| CF-24 | sampler | The sampler checks neither `pointer < K` nor no-`<mask>`. It relies on `−∞` logits, with `PointerError` as the backstop | `scmd/model/sample.py`; `scmd/model/heads.py:198-211` | read | none (by design; recorded) |
| CF-25 | sampler | The guidance path is never exercised: the screen refuses it, and no driver builds `batch_uncond` | `tools/measure/sampler_screen.py:118` | read | none until guidance is wanted |
| CF-26 | M7 | pass@k never reaches the metric store. The only production `log_eval` logs held-out loss, and pass@k goes to a JSON payload | `scmd/train/run.py:1717` | read | WR |
| CF-27 | M1 | The axiom check fails open on a REPL or env problem, and `axioms_ok` defaults to `True` | `scmd/lean/verify.py:297,544-552` | read | GAP |
| CF-28 | M7 | Stale prose: `harness.py` says M1's verdict carries no positions (it now does), and `verify.py:627` cites a test that does not exist | `scmd/eval/harness.py:48-52` | read | doc |
| CF-29 | M7/M9 | M7 imports M9, against P12's "nothing imports M9" (already filed as WR-112) | `scmd/eval/agreement.py:81`; `scmd/eval/cli.py:316,361` | read | WR-112 |
| CF-30 | M1/M7 | There are three definitions of the ambient theory `A`: whitepaper §3; `AMBIENT_V1`, a module-prefix rule under which every non-`Mathlib.` constant is ambient (digest `0d7206a64be4000c`); and Article 2, whose 2(b) names that very rule as the defect. Article 8 demands one | `scmd/lean/ambient.py:213-221` | read | maintainer ruling |
| CF-31 | M1 | Whitepaper §3 v1.2 says the instance is elaborated hypothesis-style; the verifier elaborates `theorem <ns>.scmd_target … := π` with real names in the header environment | `scmd/lean/verify.py:183-213` | read | whitepaper amendment |
| CF-32 | constitution | The constitution is unmerged. By its own map, Articles 8 and 11 are not built, 12 is not a LeanDLLM test, 2 is only checked with empty declared lists, and 5 and 6 refuse only partially or opt-in | `corpus/constitution@44159e5:doc/corpus-constitution.md` § Enforcement map | read | maintainer (merge) |
| CF-33 | identity | The as-built `corpus_id` folds `tokenizer_id`, so no identity is tokenizer-free; row 7's `database_id`/`view_id` split addresses it | `scmd/common/ids.py:93-133` | read; re-read 2026-10-01 | row 7 ruling. **2026-10-01:** ruled and adopted on `corpus/v5d-view` (`97ce141`). There `view_id` (`scmd/data/view/spec.py:133`) folds the database and the tokenizer separately. Main is unchanged |
| CF-34 | identity | Row 7(iv) says a run refuses a shard whose `view_id` differs from its config's. On `corpus/v5d-view` that half is not built. The run records the shard's `view_id` and compares the universe sidecar's bytes, and no config names a `view_id` | `corpus/v5d-view@535f8b0:scmd/train/run.py:1487-1509`; `scmd/data/view/spec.py:133` | read | GAP (on the branch), before a view trains |

---

## 7 · What the Lean file proves

The headline theorems. The generated register lists every theorem and the clauses each serves.
All of them are checked on each `lean`-tier run, and none rests on an axiom beyond `propext`,
`Classical.choice` and `Quot.sound`.

| theorem | what it buys |
|---|---|
| `vocab_contract_iff` | Every pointer label reads back as its own slot exactly when `V_shard = V_model` |
| `gap_runs_016` | Under a larger model vocabulary, every pointer label reads as a word: GAP-RUNS-016 in general |
| `compatible_reads_pointers` | A compatible pipeline reads every pointer the shard wrote |
| `compatible_excludes_gap_runs_016` | …and so cannot suffer GAP-RUNS-016 |
| `hyp_implies_full` | The builder's sufficiency implies the verifier's, by weakening |
| `cex_fullEnv_not_hyp` | …and not conversely: "the gold proof elaborated" is strictly weaker than the roundtrip |
| `scmdb_row_sufficient` | A roundtrip certificate, the premise partition and a covering view give sufficiency, keeping the roundtrip's `transparent` premises real |
| `release_sufficient` | A published release gives both notions for every covered row, the hypothesis-style one keeping its `transparent` premises real |
| `view_sufficient_of_oracle` | A v5d view row that passes the gold oracle is sufficient in the verifier's sense, with the surplus counted as ambient |
| `cex_view_surplus` | …and the surplus is load-bearing: an empty BASE can pass, so a view does not inherit `release_sufficient` |
| `records_sufficient_of_oracle` | The as-built path's sufficiency rests on the S3 oracle hypothesis |
| `cex_bookkeeping` | The count check alone buys nothing (CF-04) |
| `art3_makes_art1_total` | Article 3 is what makes Article 1 total |
| `false_slot_trivializes` | One false slot solves every target (Article 11(b)) |
| `codec_roundtrip_iff` | The codec round-trips exactly the admissible text (GAP-TOK-001) |
| `repoint_render` | Re-pointing dependencies to slots preserves the rendered proof |
| `raiseK_covers` | The per-epoch `K` never truncates gold |
| `shuffle_invariant` | An equivariant model and rule make the BASE-shuffle ablation a tautology |
| `cex_lowest_index_tiebreak` | …unless ties break by index: the formal float caveat |
| `steps_le_length` | Any denoising chain ends within `Ly` steps |
| `block_quota_completes` | The quota schedule ends in exactly `S` steps, whatever the rounding |
| `repair_is_local` | Repair's locality (C3) follows from carry-over alone |
| `framesOf_correct_iff` | `frames_of` is right exactly for positions not revealed at step 0 (CF-23) |
| `vocab_checked_before_lease` | No run holds the GPU without passing the vocabulary check |
| `resume_exact_of_complete` | A complete snapshot resumes bitwise |
| `resume_breaks_when_snapshot_drops_read_state` | A snapshot that drops read state does not (CF-18) |
| `cex_fail_open` | An uninspected axiom reply still verifies (CF-27) |
| `pipeline_pointer_sound` | Output constraint + a support-respecting sampler + real names ⇒ the renderer never raises |

What no theorem here can show: that the Python *implements* any of these models. That is what the
tags and their tests are for.

---

## 8 · Maintenance

- **When you change a seam:**
  1. Find its clause in the generated register.
  2. Change the code, and the Lean clause if the contract itself moved.
  3. Run `make spec-register`, then `make spec-check`.
- **Adding a clause:**
  - Put a docstring on a top-level `def`, `abbrev`, `structure`, `inductive` or `theorem`.
  - Start its tags with `@clause MC.<AREA>.<NN>`, then at least one status tag.
  - Tags go one per line. The grammar is at the top of `tools/spec_contracts.py`.
- **A red unit check means one of these:**
  - A cited symbol, test, gate key, measurement, gap id or phrase no longer exists.
  - A mirrored constant moved.
  - The register is stale (regenerate it).
  - A finding is cited by nothing.
  - A forbidden construct appeared.
- **A freshness probe firing means a finding was fixed.** Update its row in §6 (move it to a
  "closed" note with the fixing commit), drop or reword the `@violated` tags that cite it, and
  regenerate the register.
- **Re-certifying.** After a change that moves evidence (a cited test, a stage report, a finding),
  run `make certify-contracts` on the host that has the tiers, from a clean tree. Commit the record
  and the page together, from that host, like a stage report.
  - The page shows a banner when the spec or this doc changed after the last certification.
  - A clause added since then reads **uncertified**.
- **A red dashboard check means the page is stale.** Run `make contracts-dashboard`. The unit
  suite never re-runs the evidence; `make certify-contracts` does.
- **A red lean-tier check means the file no longer elaborates cleanly**, or a theorem now rests on
  a non-standard axiom. Read the message before touching the proof: a toolchain change is a fact
  about Lean, not a stale proof.
