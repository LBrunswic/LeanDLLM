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

Tests: `tests/unit/test_train_k_bucket.py`, 15 cases: 13dfd81's eight bucketing cases (its two
selection and gold-REST cases are not ported) and seven new ones — a key list of the wrong length,
a bucketed stream over a universe, the digest naming the rule when two orders coincide, the default
stream bit for bit, the channel refusal, `final_k` against `choose_k`/`raised_k`, and `final_k`'s
refusal under an ablation.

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
