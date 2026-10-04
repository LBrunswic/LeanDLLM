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
