# corpus v5e — the pipeline half of Phase 6 (2026-10-04)

Scope: the corpus v5e plan, Phase 6, the training pipeline (`scmd/train`, the pipeline's side of
`scmd/data` and `scmd/eval`), so that `scmd.train.run` can train a v5e D7 arm from an
`scmd-view/2` shard. Branch `corpus/v5e-pipe`, cut from `corpus/v5e-view2` @ `2f565a7`, on node1.
No GPU was used: node1 runs the multi-day B-7 build, and every figure here is a CPU figure.

## 1. K-bucketing, ported by hand from 13dfd81

Only the bucketing half of `13dfd81` is ported; its v5b half (`data.selection`, wide shards, the
gold-REST budget) is not.

| piece | where | what it does |
|---|---|---|
| `raised_k` | `scmd/data/assemble.py` | the one definition of `assemble`'s raise of `K` to fit the gold set |
| `collate(k_bucket=True)` | `scmd/data/dataset.py` | the premise axis is the batch's largest `K`, not `K_MAX` |
| `IndexStream(bucket_of, micro_batch)`, `bucketed_order` | `scmd/train/loop.py` | each epoch's permutation reordered into single-`K` micro-batches; full chunks shuffled together by a derived stream, per-`K` remainders last; the digest names the rule and the micro-batch |
| `data.k_bucket` (optional, default false) | `scmd/train/run.py` | in `MATCHED_FIELDS`; `ShardSource.final_k` keys the stream with `choose_k` and `raised_k` over the dataset's own `deps_of` |

`ScmdDataset.deps_of` is new: the gold set `__getitem__` and `final_k` both read, so a v5d view
(gold by id in the shard) and a v1-v5c shard (gold from `deps.jsonl`) are keyed by the same rule
they are assembled with. Without `data.k_bucket` every path is what it was; `configs/micro.toml`
declares the key, as the search tier declares every optional key.

Tests: `tests/unit/test_train_k_bucket.py`, 16 cases: 13dfd81's eight bucketing cases (its two
selection and gold-REST cases are not ported) and eight new ones — a key list of the wrong length,
a bucketed stream over a universe, the digest naming the rule when two orders coincide, the default
stream bit for bit, the channel refusal, `final_k` against `choose_k`/`raised_k`, `final_k`'s
refusal under an ablation, and a bucketed source reporting each batch's K (for the MFU).

**The MFU of a bucketed step** (found while wiring §4, fixed in this branch). `Runner.step_row`
priced every example at `flops_per_example(cfg)`, which is the `k_max` geometry. A K-bucketed batch's
premise axis is its own bucket. At the v5e pilot, the dense count of a K = 16 step is 5.3 times its
real FLOPs (1,221.6 against 231.3 GFLOP per example, forward plus backward), so a card running such
a step at an MFU of 0.2 would log 1.06, and `metrics.mfu` raises above 1. Now both sources report each
batch's `(K, examples)` (`drain_shapes`; `ShardSource` only when bucketed, so a dense pre-v5e run is
priced exactly as before). A step's FLOPs and tokens are the example-weighted mean over its batches
at each batch's K (`flops_per_example(cfg, k=K)`), and a skipped step's and the in-loop eval's
batches are drained unpriced.

## 2. The schema contradictions: `VOCAB_SIZES`, `K_MAX`, `LT`

- **`VOCAB_SIZES` = (2,560, 16,384, 32,768).** cst2k's pre-registered rule is "2,048, or 2,560 if
  the base exceeds 1,536 rows"; the base measured 1,846 rows on the 4A release, and the artifact's
  `CARD.json` says `V = 2560`. Only the measured branch is admitted: 2,048 stays refused by both
  readers of the tuple (`ShardGeometry.check`, `check_vocab_layout`). It is a widening, so no
  `*_SCHEMA` major moves: no existing shard or artifact changes meaning. The Lean spec's mirror
  (`spec/SCMDContracts.lean`, `vocabSizes`) moves with it; its two theorems over the list still
  hold by `decide`, and the file elaborates with no message under its pinned toolchain
  (`lean SCMDContracts.lean`, Lean 4.31.0, rc 0, no output). `tests/fixtures/schemas_golden.json`
  is regenerated; `VOCAB_SIZES` is its only changed key.
- **`LT = 128`, `K_MAX = 64`, `K_CHOICES = (8, 16, 32, 64)` do not move.** They are the pre-v5e
  shard geometry: every v1-v5d manifest records them and `scmd.data.shard` refuses any other
  value, `collate`'s defaults pad every pre-v5e batch to them, and the model's defaults golden is
  taken at them. The v5e path never reads them. Its geometry is the model tier's (`Lt` 256,
  `k_max` 128), checked equal to the geometry the view was built at, and its collate receives it
  explicitly (§4). A v5e example's `K` is the bucket of its own slot count, not a draw from
  `K_CHOICES`. `schemas.py` now says so beside the constants.

Tests: `tests/unit/test_schemas_v5e.py`, 6 cases.

## 3. The consumers that read "the pointer offset" (model note §7)

| consumer | before | now |
|---|---|---|
| `SyntheticSource` | tokens in `[8, V_tok)`, pointers at `V_tok + j`, no handles or roles | tokens in `[8, V_out)`, pointers at `V_out + j`; a v5e tier gets handles (distinct, each slot opening with its own), a quarter of target and slot positions as index tokens, and roles, drawn after every pre-v5e draw |
| `flops_per_example` | output head `2·d·V_tok·Ly` | `2·d·V_out·Ly`: a core arm's core rows are scored at every position |
| `negate.probe_batch` (P17) | not ported: no handles, so a v5e model refused it | ported: `V_out`, handles and roles; `_logits` passes the two channels; `output_delta` splits vocabulary and pointer blocks at `V_out` |
| `InLoopEval`'s t = 1 pointer metrics | `_add_ptr_t1(…, model.cfg.vocab_size)` | `output_vocab(model.cfg)` |

At `n_core = 0` and `index_pool = 0` every one reduces to its old self. The pre-v5e
`SyntheticSource` and `probe_batch` batches are pinned bit for bit against digests taken with
`2f565a7`'s code for `small`, `perm` and `pilot`. The late-anchoring `bmm` (about 1.3 GFLOP forward
per pilot example, by the model note) is a gather written as a matmul, and the hand count still
leaves it out, so a v5e MFU is a slight undercount rather than an overcount.

Tests: `tests/unit/test_train_v5e_vout.py`, 12 cases.

## 4. The v5e data source (`scmd/train/v5e.py`)

`ShardSource.from_host` reads the shard's `manifest.json` first. An `scmd-view/2` view goes to
`_from_view_v5e`, which builds `V5eSource`, and only for a caller that reads v5e batches
(`v5e_ok`, passed by `build_runner`). Every other caller is refused with the reason: the eval CLI
and the probe and measure tools decode pre-v5e `ScmdDataset` examples through an HF tokenizer.

**What a batch is.** Each row is assembled per load `(run seed, epoch, row)` by the view's own
`V5eAssembler`, at the MODEL tier's `V_tok`, `n_core`, `k_max` and `H`. The parameters the view
was built with are read back from the manifest's copy of its spec: the K buckets, the cutoff and
its budget, and the distractor draw. Rows are collated by the view's own `collate_v5e` at the model's
`Lt`, `Ly` and `Lp`, passed explicitly. The model's value contract (`check_v5e_batch`) is checked
on the CPU for every batch. The batch carries `target`, `target_mask`, `proof`, `proof_mask`,
`premise`, `premise_len`, `premise_mask`, `premise_role`, `slot_handle` and `spans`. With
`data.k_bucket` the premise axis is the batch's largest K bucket; without it, `k_max`.

**What is checked, and refused** (`V5eError`, re-raised as `RunError`; the run-level checks happen
before the lease, in `check_shard_vocab_contract` and `shard_identity`):

| check | refused when |
|---|---|
| `data.view_id` (CF-34, row 7(iv)) | empty, not 64 hex (the configs' placeholder), or not the manifest's `view.view_id` |
| tokenizer | `data.tokenizer` or the shard's tokenizer is not `cst2k`; the shard's `tokenizer_id` is not this repo's cst2k card's (re-derived from its files) |
| V, the tokenizer half | the shard's V is not in `(0, V_tok]`; at the encode stage it is not exactly `V_tok` |
| geometry | `lt`, `ly`, `lp`, `k_max` or `index_pool` differ from the view's; the K buckets do not end at `k_max`; the role table is not the view's 11 rows; the model has no index tokens |
| the arm (`ARM_OF_TIER`, model tier → arm) | an unknown v5e tier; no committed list; list length ≠ the tier's `n_core`; a non-empty list built from another database (its ranking is another split's) |
| the id layout, the pointer half | the assembler's `(V_tok, V_out, index_base, overflow_id, k_max, H)` ≠ the model's |
| the split | a split name the view's `splits.json` lacks (`temporal`), or one that selects nothing |
| bytes | any shard file whose sha256 is not the manifest's (`Shard2(verify=True)`) |
| the count | `data.n_examples` ≠ the rows train-side in every named split |
| an encode-stage view | a target or proof cut at collate (its build refuses those rows); a slot view over `Lp` is counted at both stages, never refused (§6's fix) |
| a gate run | a view not at the encode stage; view code moved since the build (recorded for every run as `view_code_same`) |
| options with no v5e meaning | an ablation; `data.k_choices` |

A view whose core-list names do not all resolve keeps the unresolved names' rows, unused, and reports
them (`n_unresolved`, the first 20 names), as the view's design asks. The start event records the
view, the arm, the core list's path and sha256, the resolution, the id layout and the view code
check (`data` beside `hard_negatives_dropped`).

**K-bucketing.** `V5eSource.final_k(epoch, row)` runs the assembly once more and takes its `K`. A
v5e K is the bucket of the slot count after the per-load distractor draw and the context cutoff, so
no cheaper rule is the same rule. The stream is §1's.

**The split, keyed by `assignment_by_id`.** The training universe is the view's `train_rows` over the
named splits, by const id. The in-loop held-out eval (`[eval]`), when enabled on a v5e view, uses the
same keying. `heldout_design` takes the view's splits (`file`, `novel_premises`) and `decls` = the
shard's const ids as strings. `EvalDesign.splits` is new and stays out of `design_sha`, so no
pre-v5e design moves. `InLoopEval` aggregates over the design's splits. An `[eval]` whose population
the run trains on, because `data.split` names fewer splits than the view has, is refused.

**Decoding.** The pre-v5e text decoders (`scmd.eval.harness.render_candidate`, `trace.token_text`,
`smoke.structural_row`) render through an HF tokenizer and a base-name list, and a v5e id sequence
cannot reach them. `V5eSource.decode(ids, assembled, tok=, name_parts=)` is the view's
`decode2.decode_proof` at the source's layout and arm. A pointer `V_out + j` becomes slot `j`'s
constant, a core id `V_tok + j` becomes the arm's `j`-th constant, and `⟨self⟩` becomes the target.
An index id or `⟨c⟩` raises.

Tests: `tests/unit/test_train_v5e.py`, 48 cases on a hand-built 48-example view and two test tiers
that differ in `n_core` alone. They include a real `build_runner` over the view, K-bucketed: the
loss falls and every step scores gold pointer positions. They also include the in-loop eval on a
core arm.

## 5. Configs, `V_tok`, R9, and the checkpoint policy

**`V5E_V_TOK = 2,560`** (`scmd/model/scmd.py`), cst2k's V by the pre-registered rule; it was 2,048,
the rule's other branch, and no checkpoint was trained at it. The R9 bands move with `V_out`. Measured
at construction on node1's CPU (2026-10-04), with each arm's own `K/(V_out + K)` at `k_max = 128`:

| tier | `n_core` | `V_out` | params | `K/(V_out+K)` | R9 realised, mass / argmax [m] |
|---|---:|---:|---:|---:|---|
| `pilot_v5e` (arm `none`) | 0 | 2,560 | 40,471,041 | 0.04762 | 0.04764 / 0.04948 |
| `pilot_v5e_top100` | 100 | 2,660 | 40,522,241 | 0.04591 | 0.04594 / 0.04688 |
| `pilot_v5e_leancore` | 256 (placeholder) | 2,816 | 40,602,113 | 0.04348 | 0.04351 / 0.04427 |
| `micro_v5e` | 0 | 2,560 | 7,714,049 | 0.04762 | 0.04764 / 0.04948 |
| `small_v5e` | 0 | 2,560 | 315,889 | 0.04762 | 0.04764 / 0.04948 |

All five are bracketed and inside `[S9]`'s bands: mass within `[0.5, 2.0]` times the arm's figure,
argmax within `[2e-4, 0.30]`. As before (model note §5), the calibration batch's index-token shares
are assumed, not taken from a view. `[S43f]`'s `eval.s43f_r9_in_band.<arm>` is to be measured on
the cst2k view before launch.

**The configs.** `pilot40m-v5e.toml` (and so its three arms), `micro-v5e.toml` and `tiny-v5e.toml`
now carry:
- `split = "file,novel_premises"` (tiny: `""`). The v5e split has no temporal side, and the old
  value would have been refused by the v5e source.
- `k_bucket = true`.
- `view_id`, a placeholder that is not 64 hex and so refuses.
- in the pilot base only, `[ckpt] keep_epochs = [16, 50]`.

The arms still differ in `run.tier` and `run.model_tier` alone, and the model tier names the arm
(§4). Values still unknown, and refusing a launch:

| value | refused by |
|---|---|
| `data.shard` (`corpus_v5e_ml_view`) | no manifest under the host's shard root |
| `data.view_id` | not a view_id; once real, any other view's |
| `data.n_examples` (150,000, a stand-in) | the trainable count the view's split gives |
| the hosts' `tiers_allowed` | `check_host_allows` on CUDA |
| the Lean core's length (256) | the arm's core list length (`resolve_arm`); the list on the view branch has 171 names, built from the 4A database, which a Phase B view also refuses (§4) |

No longer placeholders: `data.tokenizer = "cst2k"`, which resolves to the repo's card and is checked
against the view's `tokenizer_id`, and `V_tok`.

**The checkpoint policy.** `[ckpt] keep_epochs` (optional) names epochs whose end-of-epoch
checkpoint `prune` never deletes. They are resolved to steps against the realised
`steps_per_epoch` (`RunSpec.ckpt_keep_steps`) and handed to `ckpt.prune(keep_steps=)` by
`Runner.checkpoint`. A named epoch past the run, or one whose end is not a checkpoint step, is
refused. With the pilot's `retain = 16` and `pin_first = 16`, a 100-epoch run keeps epochs 1-16, 50
and 85-100: 33 checkpoints, against 32 without the policy. Epoch 50 would otherwise be pruned at
epoch 66.

Tests: `tests/unit/test_train_v5e_configs.py`, 22 cases; `tests/unit/test_model_v5e_tiers.py`,
its R9 rows at 2,560.

## 6. The CPU smoke (node1, 2026-10-04; no GPU)

**What ran.** The code was this branch merged with `corpus/v5e-view2` @ `605b547` (the view's tip
when the smoke ran), in a throwaway worktree. The merge commit was never pushed or kept. The view
code there is exactly the view branch's, so the smoke view's `code_sha` matches (`view_code_same`).

**The view.** The view branch pinned Phase B build 5 as the final release at 19:37 (`d893bd9`,
`release-b5`, database `0b031c70…`). The smoke therefore used build 5, not the build 4 the brief
named. It was built with the view's own CLI from that release:
`cli2 build --spec config/views/v5e-mathlibonly-b5-cst2k.toml --limit 12000`, cst2k's base,
symbols stage. That took 1 min 52 s with a 2.65 GB peak. Then `cli2 splits`.

| | |
|---|---|
| view_id | `079026eab61833c7…` |
| examples | 2,944 (12,000 rows read; all print family, because cst2k's base refuses the term family, its O1) |
| universe | 5,285 constants |
| tokenizer | cst2k base, V 1,846, `tokenizer_id` `2f87e9eba4680547…` (this repo's card) |
| splits | `file`: 131 test rows; `novel_premises`: 170; 2,676 train rows in both |

**The run.** The real entrypoint:
`python -m scmd.train.run --config configs/tiny-v5e.toml --host node1-pipe-smoke --set data.shard=v5e_b5_cst2k_smoke --set data.view_id=079026ea… --set data.n_examples=2676 --set data.split=file,novel_premises --set run.device=cpu`.
The host config put every path under a scratch `data_root`. Run settings and resource use:
- `small_v5e`, arm `none`, K-bucketed, micro 8 × accumulation 4;
- 84 steps per epoch × 4 epochs = 336 steps, 0 skipped;
- 14 min 01 s wall, 1.85 GB peak RSS, median step 2.43 s on 4 threads.

| | epoch 0 | epoch 1 | epoch 2 | epoch 3 |
|---|---:|---:|---:|---:|
| training loss, epoch mean | 6.653 | 4.383 | 2.703 | 1.977 |

Step 1: 8.023; step 336: 1.827. The **gold pointer share** (`ptr_frac_gold`, scored positions whose
gold is a pointer) was above 0 at every one of the 336 steps: min 0.00291, mean 0.00727.

**Held out, keyed by `assignment_by_id`.** I scored the final checkpoint (step 336) through the
in-loop eval on the 268 held-out rows (`file` 131, `novel_premises` 170; 4 `t` draws). A fresh init
of the same tier is the reference.

| | fresh init | trained (raw) | trained (EMA) |
|---|---:|---:|---:|
| held-out loss, union | 8.013 | 2.047 | 6.369 |
| `file` / `novel_premises` | 8.016 / 8.012 | 1.836 / 2.171 | 6.309 / 6.403 |
| pointer-position loss | 7.916 | 6.628 | 7.275 |
| at t = 1: slot argmax = the gold slot | 0.0083 | 0.0626 | 0.0520 |
| at t = 1: slot argmax is a gold slot of the example | 0.0649 | 0.2602 | 0.2722 |
| at t = 1: full-output argmax = the gold pointer | 0.0008 | 0.0000 | 0.0000 |

(The EMA at decay 0.999 has seen 336 updates, so it is mostly the initialisation.)

**Read, with what it does not show.** The loss falls on the training rows and on the held-out rows.
Among the slots, the trained model puts a gold slot first four times as often as a fresh one (0.260
vs 0.065). But **pointer emission collapsed**. The predicted-pointer share (`ptr_frac_pred`) fell
from 0.052 (mean of the first 21 steps) to 0.00021 (the last 21), against a gold share of 0.0073. At
t = 1 the joint argmax never chose a pointer. This is R9's named failure at the low end: it is below
the band of a factor of five either side of the gold rate. At this width (d = 48, 316K parameters)
and on 2,676 examples whose proofs average 16.9 base symbols against `Ly` = 384 (95% `<pad>`
positions), it is not evidence about the pilot. It is the first thing the micro and pilot runs'
R9 monitor should be read for.

**The micro-v5e rung: one epoch, on CPU.** The same view and entrypoint, `configs/micro-v5e.toml`
(`micro_v5e`, 7.71M parameters, micro 8 × accumulation 8 = 64, K-bucketed), with `--set
perf.compile_model=false --set perf.flex_cross_attention=false` (FlexAttention is refused on CPU) and
`--set optim.warmup_steps=10` (the config's 200 does not fit a 42-step run). Results:
- 42 steps, 0 skipped; 39 min 16 s wall, median step 54.5 s on 4 threads, 7.28 GB peak RSS;
- loss 7.861 at step 1 and 1.197 at step 42, window means (7 steps each) 5.106, 3.048, 2.278,
  1.673, 1.473 and 1.212;
- `ptr_frac_gold` above 0 at every step (min 0.00443, mean 0.0071).

The emission collapse repeats, faster: `ptr_frac_pred` was 0.047 over the first 7 steps and 0.000
over the last 7. Two rungs and one sample are not a diagnosis. The candidates to rule out before the
pilot are the canvas (95.6% of `Ly` = 384 is `<pad>` on this sample, where P17's `pad_weight` and
`eos_terminator` exist for exactly this) and capacity or early training. A pipeline cause is less
likely, because held-out slot ranking improved (above), but it is not excluded.


## 7. Measured CPU costs of the source (the smoke view, node1, under B-7's load)

| quantity | value |
|---|---|
| `V5eSource.from_host` (open, verify every file's sha256, splits, core list, assembler) | 0.69 s |
| assembly, per example (warm) | 1.11 ms |
| collate, per example, with the model's contract check / without | 0.757 ms / 0.096 ms |
| the K-bucket pass (`final_k` over 2,676 train rows, one epoch) | 3.06 s (1.14 ms per row) |
| K buckets at epoch 1 (16 / 32 / 64 / 128) | 1 / 724 / 1,817 / 134 rows |
| slots per example | mean 42.2, max 102 |
| target / proof length (base symbols) | mean 80.9 / 16.9; proof max 261 |
| cut at collate (symbols stage), per 800 examples | 3,257 slot views over `Lp` = 80 (9.7% of slots), 2 targets over `Lt` = 256, 0 proofs |

On the 4A development view (stand-in tokenizer, 166,547 train rows), assembly measured 2.6 ms per
example warm, 1.7 ms with the shard's arrays resident in RAM, and 25.7 ms cold. About 80% of
the time is the view's `fill_read`, which reads memmap slices element by element (cProfile, 100
examples).

**What it costs a pilot epoch, as arithmetic, not as a measurement:** at about 2 ms per example
twice (the K pass and the batch) plus 0.8 ms of collate, about 4.8 ms of synchronous CPU per
example; for 150,000 examples, about 12 minutes per epoch and about 20 hours over 100 epochs on
the training process's critical path. `Runner` calls the source inside the step (GAP-M5-011: no
prefetcher). Whether that is significant depends on the GPU step time per K bucket, which nobody
has measured (§8).

## 8. What remains before a GPU launch

1. **The final view.** Build 5, encoded with the FITTED cst2k (encode stage, `[geometry] refuse` on).
   Its `view_id` goes into `data.view_id`, its trainable count over `file` and `novel_premises` into
   `data.n_examples`, and its directory name into `data.shard`. The view must be placed under each
   launch host's `$data_root/shards/`. At the encode stage the source requires the shard's V to be
   exactly `V_tok` (2,560), and refuses a target or proof cut.
2. **The core lists, rebuilt from that view's train split** (`cli2 cores`). The lists on the view
   branch were built from the 4A database, and the source refuses a non-empty list from another
   database. The Lean core's length then replaces `V5E_LEAN_CORE_N_CORE_PLACEHOLDER` (256; the 4A
   list has 171). That moves the Lean-core tier's tied table, so its R9 row (§5) must be measured again.
3. **The hosts' `tiers_allowed`** for `pilot40m-v5e-{none,leancore,top100}` (and `micro-v5e` where
   it runs) on the launch hosts: the RTX 5080s, ws-rtx4090, and node1.
4. **The throughput and VRAM probe per K bucket** {16, 32, 64, 128} at micro 8, on an RTX 5080 (16 GB)
   and on node1's 4090 once B-7 ends. It decides micro 8 × accumulation 8 (at K = 128 the encoder
   reads 10,496 keys, twice the pilot's) and `[S43f]`'s pre-registered fallback (60 epochs if a run
   would take more than 2.4 days). It should also price the data side, §7: the source runs in the
   step with no prefetcher (GAP-M5-011), and `final_k` doubles an epoch's assembly. The K mix the
   probe weights by is the view's: 0 / 27% / 68% / 5% at epoch 1 of the smoke view. Nothing here
   measured a GPU.
5. **R9 on the cst2k view.** The calibration batch's index-token shares are assumed (model note §7).
   `[S43f]`'s `eval.s43f_r9_in_band.<arm>` should be derived on the final view. The smoke's
   emission collapse (§6) is what the in-loop R9 watch is for.
6. **`[S43f]` into `config/gates.toml`** by the maintainer's ruling. The population draw is
   committed before launch.
7. **The v5e evaluation harness** for verified pass@32 is not built. It needs sampling,
   `V5eSource.decode`, and kernel-mode `rowcheck` through `scmd/lean` (`v5e_verify.py`, design §7),
   and it needs the view's `decode2` to work with cst2k (§9).
8. **Merging** this branch with the view branch. A throwaway merge with `605b547` was clean and is
   what the smoke ran on (§6); its suite figures are in §10.

## 9. Asked of the view and tokenizer owners

- **View: a cheap plan step in `V5eAssembler`.** `final_k` runs the full assembly once more per row
  per epoch, because a v5e `K` is only known after the per-load draw and cutoff, and a copy of that
  first half here would be a second definition. A `plan(i, seed=, epoch=)` that returns the slot
  list and `K`, and that `assemble` itself calls, would make the K pass cost the draw and the
  cutoff only. Profiled, `fill_read` is about 80% of an assembly.
- **View: `fill_read` reads memmap slices element by element** (`[int(x) for x in ids]`). On the 4A
  view it costs 2.6 ms per example warm and 25.7 ms cold. With the shard's arrays in RAM it is
  1.7 ms (`np.asarray(...).tolist()` would remove most of the rest). A resident `Shard2` option, or
  the vectorised read, is the view's to choose.
- **View + tokenizer: `decode2.decode_proof` calls `tok.decode(run)`**, and `Cst2k.decode(ids,
  filled)` requires `filled`. Decoding a cst2k proof therefore raises today; it works with the
  stand-in. Fitted cst2k tokens can also carry name slots (`arity > 0`), which decode2's run-wise
  decode never fills. Both are needed before the v5e eval harness can render a cst2k proof.
- **View: the D7 core lists from build 5's train split** (§8.2), and the Lean core's final length,
  so that the model's placeholder can be replaced.
- **View / tokenizer: slot length.** At the symbols stage 9.7% of the smoke view's slot views exceed
  `Lp` = 80 base symbols. The build refuses rows by target and proof length only, so slot cuts are
  counted, not refused, at both stages (§4). Whether `Lp` should move once cst2k's stream-length
  census exists is the plan's question (model note §5); the pre-v5e rule was
  `premise_under_lp_frac_min = 0.90`.
- **View (an observation from the smoke build's own manifest, not a check of mine):** build 5 with
  cst2k's base reports `definitions_with_equations: 0` and `companions_without_marker_row: 2095`. The
  equation-lemma companions (D4) may not be served in a cst2k-base view.
- **Contracts register:** CF-34's run half is built here (`check_view_id`, enforced in
  `check_shard_vocab_contract`, `shard_identity` and `V5eSource.from_host`). The register still says
  "not built" (`spec/SCMDContracts.lean` MC.SRC.11, `doc/module-contracts.md` CF-34), and its
  `@branch` tag grammar admits only `corpus/constitution` and `corpus/v5d-view`. Its owner moves it
  when this merges.

## 10. Tests and the suite

The full `unit` + `cpu` suite on node1, under the capped command (`systemd-run --user --scope
-p MemoryMax=24G nice -n 10 ionice -c2 -n7`, 4 threads, `SCMD_TIERS=unit,cpu`), beside B-7 and
the view's build-5 build:

| tree | passed | failed | skipped | deselected | xfailed |
|---|---:|---:|---:|---:|---:|
| `2f565a7`, the base (legacy artifact `chmod 444`) | 5,098 | 0 | 2 | 234 | 5 |
| this branch's tip (`0221f14`) | 5,203 | 0 | 2 | 234 | 5 |
| `0221f14` merged with `corpus/v5e-view2` @ `605b547` (throwaway, not kept) | 5,198 | 0 | 2 | 249 | 5 |

The merged tree's lower count is the view branch's own: its `bbde271` moves the end-to-end release
tests to the `measure` tier (15 more deselected under `unit,cpu`), and it adds unit tests of its
own. The merge had no conflict.

The +105 are 104 new cases and one parametrised case
(`test_cli_names_resolve.py[scmd.train.v5e]`, which walks every module). The new cases are in
`test_train_k_bucket.py` (16), `test_schemas_v5e.py` (6), `test_train_v5e_vout.py` (12),
`test_train_v5e.py` (48) and `test_train_v5e_configs.py` (22). `test_model_v5e_tiers.py`'s R9 rows
moved to 2,560 with no change in count.

The full suite at `027c95a` found one failure that the per-commit targeted runs missed. The
contracts dashboard (`doc/module-contracts.html`) renders from the spec, whose `vocabSizes` mirror
moved in `e598d94`. It is re-rendered here (`tools/contracts_dashboard.py render`). The page now
carries its own notice that the spec changed after the last certification. Re-certification
(`make certify-contracts`, which runs the `lean` tier) is the contracts owner's.

**Negative controls.** Every guard this branch adds was run against a sabotaged copy of the code,
one sabotage at a time, with only the guard's own test run against it and the file restored
byte-identical afterwards (`scratch/sabotage.py`, not committed). All 59 cases failed their test,
re-run together on the final code:
- K-bucketing: 8 cases;
- `VOCAB_SIZES` and the Lean mirror: 3;
- the V_out consumers: 10;
- the v5e source and its run-level wiring: 24;
- the configs and the checkpoint policy: 6;
- truncation: 2;
- the bucketed FLOP count and the v5d `view_id`: 6.
