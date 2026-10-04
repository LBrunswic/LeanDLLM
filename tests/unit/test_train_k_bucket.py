"""K-bucketed batching: it reorders, it never reweights, and it computes the same function.

Ported by hand from 13dfd81's bucketing half for the corpus v5e pilot (its v5b selection and
gold-REST budget half is not ported). Three claims carry the whole mechanism, and each has a test
here rather than a paragraph:

  * the bucketed epoch is a PERMUTATION of the dense one — same rows, same `K` draws — so an arm
    trained with it sees exactly the examples its control sees;
  * dropping the premise columns past a batch's largest `K` changes no real logit, because those
    slots are masked and their pointer logits are `-inf`;
  * the stream's digest names the rule, so a resume that toggles bucketing or moves `micro_batch`
    is refused rather than continuing on a different batch composition.

`ShardSource.final_k` — the key the stream groups by — is checked against the `K` the dataset
actually assembles, so the stream and the collate cannot disagree. The v5e source's key is checked
the same way in `test_train_v5e.py`.
"""

from __future__ import annotations

from collections import Counter

import numpy as np
import pytest
import torch

from scmd.train.loop import DataPositionDrift, IndexStream, bucketed_order

KS = (8, 16, 32, 64)


def _k(epoch: int, row: int) -> int:
    """A stand-in for `ShardSource.final_k`: pure in (epoch, row), uneven across buckets."""
    return KS[(row * 7 + epoch * 3 + row // 5) % 4]


# ── the ordering ─────────────────────────────────────────────────────────────────────────────────

def test_bucketed_order_is_a_permutation_of_single_key_chunks_with_the_remainders_last():
    index = list(range(1000))
    keys = [_k(0, r) for r in index]
    out = bucketed_order(index, keys, micro_batch=16, seed=123)
    assert sorted(out) == index, "a reordering, never a resample"
    key_of = dict(zip(index, keys))
    n_full = sum(c // 16 for c in Counter(keys).values())
    for i in range(n_full):
        chunk = out[16 * i:16 * (i + 1)]
        assert len({key_of[r] for r in chunk}) == 1, f"full chunk {i} mixes K"
    assert len(out) - 16 * n_full < 16 * len(KS), "only the per-K remainders trail"
    assert out == bucketed_order(index, keys, micro_batch=16, seed=123), "deterministic"
    assert out != bucketed_order(index, keys, micro_batch=16, seed=124), "the seed moves it"


def test_the_chunks_are_interleaved_so_k_does_not_track_the_lr_schedule():
    """Emitting all K=8 chunks first would put one arity under warmup and another under decay."""
    index = list(range(4096))
    out = bucketed_order(index, [_k(0, r) for r in index], micro_batch=16, seed=0)
    first_half = {_k(0, r) for r in out[:1024]}
    assert first_half == set(KS)


def test_a_key_list_of_the_wrong_length_is_refused():
    with pytest.raises(ValueError, match="keys"):
        bucketed_order([1, 2, 3], [8, 8], micro_batch=2, seed=0)


# ── the stream ───────────────────────────────────────────────────────────────────────────────────

def test_a_bucketed_epoch_trains_the_same_rows_at_the_same_k_as_the_dense_one():
    dense = IndexStream(500, run_seed=7, epoch=3)
    bucket = IndexStream(500, run_seed=7, epoch=3, bucket_of=_k, micro_batch=8)
    pairs = lambda s: Counter((r, _k(3, r)) for r in s._index)  # noqa: E731
    assert pairs(dense) == pairs(bucket)
    assert dense.index_sha256 != bucket.index_sha256


def test_take_returns_single_k_micro_batches_and_the_step_count_is_unchanged():
    s = IndexStream(500, run_seed=7, epoch=0, bucket_of=_k, micro_batch=8)
    batches = []
    while True:
        b = s.take(8)
        if not b:
            break
        batches.append(b)
    assert len(batches) == -(-500 // 8), "steps_per_epoch's closed form still holds"
    mixed = [b for b in batches if len({_k(0, r) for r in b}) > 1]
    assert len(mixed) <= len(KS) - 1, "only the tail can mix, and it is at most one per K boundary"


def test_a_bucketed_stream_over_a_universe_draws_only_that_universe():
    universe = list(range(3, 600, 3))
    s = IndexStream(len(universe), run_seed=2, epoch=1, universe=universe, bucket_of=_k,
                    micro_batch=8)
    assert sorted(s._index) == universe


def test_resume_reproduces_a_bucketed_epoch_and_refuses_a_changed_rule():
    a = IndexStream(300, run_seed=1, epoch=2, bucket_of=_k, micro_batch=8)
    a.take(8)
    a.take(8)
    pos = a.position()
    b = IndexStream(300, run_seed=1, bucket_of=_k, micro_batch=8)
    b.load_position(pos)
    assert b.take(8) == a.take(8), "the resumed stream continues exactly where the first stopped"
    with pytest.raises(DataPositionDrift):
        IndexStream(300, run_seed=1, bucket_of=_k, micro_batch=16).load_position(pos)
    with pytest.raises(DataPositionDrift):
        IndexStream(300, run_seed=1).load_position(pos)


def test_the_digest_names_the_rule_even_when_two_orders_coincide():
    """Eight rows of one key at micro-batch 8 are one chunk, so the bucketed order IS the dense
    order, and at micro-batch 16 they are all tail, the same order again. Only the rule in the
    digest tells the three streams apart, so only it makes a resume across them refuse."""
    same = lambda e, r: 16  # noqa: E731
    dense = IndexStream(8, run_seed=3, epoch=1)
    mb8 = IndexStream(8, run_seed=3, epoch=1, bucket_of=same, micro_batch=8)
    mb16 = IndexStream(8, run_seed=3, epoch=1, bucket_of=same, micro_batch=16)
    assert dense._index == mb8._index == mb16._index
    assert len({dense.index_sha256, mb8.index_sha256, mb16.index_sha256}) == 3
    with pytest.raises(DataPositionDrift):
        IndexStream(8, run_seed=3, bucket_of=same, micro_batch=16).load_position(mb8.position())


def test_bucketing_with_no_micro_batch_is_refused():
    with pytest.raises(ValueError, match="micro_batch"):
        IndexStream(10, bucket_of=_k)


def test_without_bucketing_the_stream_is_todays_bit_for_bit():
    """The default path: no `bucket_of`, the same permutation and the same digest as before."""
    from scmd.train.loop import index_digest

    s = IndexStream(257, run_seed=5, epoch=4)
    from scmd.common.rng import epoch_seed, python_random

    want = list(range(257))
    python_random(epoch_seed(5, 4)).shuffle(want)
    assert s._index == want and s.index_sha256 == index_digest(want)


# ── the collate and the model ────────────────────────────────────────────────────────────────────

def _assembled(k: int, *, lp: int = 6):
    from scmd.data.assemble import Assembled

    return Assembled(decl=f"d{k}", k=k, target=[5, 6, 7], proof=[8, 9],
                     premises=[[10 + s] * lp for s in range(k)], names=[""] * k,
                     slot_names=[""] * k, tiers=[""] * k, slot_of=[0], k_drawn=k, tier_want={},
                     tier_ceiling={}, tier_achievable={}, spans=None)


def test_collate_pads_the_premise_axis_to_the_batch_max_k_only_when_asked():
    from scmd.data.dataset import collate

    batch = [_assembled(8), _assembled(8)]
    dense = collate(batch, pad_id=0, k_max=64, lp=6, lt=4, ly=4)
    bucket = collate(batch, pad_id=0, k_max=64, lp=6, lt=4, ly=4, k_bucket=True)
    assert dense["premise"].shape == (2, 64, 6) and bucket["premise"].shape == (2, 8, 6)
    assert np.array_equal(dense["premise"][:, :8], bucket["premise"])
    assert np.array_equal(dense["premise_mask"][:, :8], bucket["premise_mask"])
    assert not dense["premise_mask"][:, 8:].any(), "everything dropped was padding"
    mixed = collate([_assembled(8), _assembled(16)], pad_id=0, k_max=64, lp=6, lt=4, ly=4,
                    k_bucket=True)
    assert mixed["premise"].shape[1] == 16, "a mixed tail batch pads to its largest K"


def test_bucketing_refuses_the_channels_it_was_never_measured_with():
    from scmd.data.dataset import collate

    with pytest.raises(ValueError, match="k_bucket"):
        collate([_assembled(8)], pad_id=0, k_max=64, lp=6, lt=4, ly=4, k_bucket=True,
                dep_index={})


def test_the_bucketed_forward_is_the_dense_forward_on_every_real_logit():
    """The claim the bucketing speedup rests on: the model computes the same function."""
    from scmd.model.scmd import PERM, Scmd

    torch.manual_seed(0)
    model = Scmd(PERM).eval()
    b, k = 2, 8
    kmax, lp, lt, ly, v = PERM.k_max, PERM.lp, PERM.lt, PERM.ly, PERM.vocab_size
    g = torch.Generator().manual_seed(1)
    prem = torch.randint(5, v, (b, kmax, lp), generator=g)
    plen = torch.full((b, kmax), lp)
    pmask = torch.zeros(b, kmax, dtype=torch.bool)
    pmask[:, :k] = True
    prem[:, k:] = 0
    plen[:, k:] = 0
    tgt = torch.randint(5, v, (b, lt), generator=g)
    tmask = torch.ones(b, lt, dtype=torch.bool)
    y = torch.randint(5, v, (b, ly), generator=g)
    y[:, :3] = v + torch.tensor([0, 3, 7])          # pointer ids into real slots
    with torch.no_grad():
        dense = model(tgt, prem, y, target_mask=tmask, premise_len=plen, premise_mask=pmask)
        bucket = model(tgt, prem[:, :k], y, target_mask=tmask, premise_len=plen[:, :k],
                       premise_mask=pmask[:, :k])
    assert bucket.shape[-1] == v + k and dense.shape[-1] == v + kmax
    assert torch.allclose(dense[..., :v + k], bucket, atol=1e-5, rtol=1e-5)
    assert torch.isinf(dense[..., v + k:]).all() and (dense[..., v + k:] < 0).all(), \
        "the dropped columns are -inf, so they carry zero softmax mass"
    lse_d = torch.logsumexp(dense.float(), -1)
    lse_b = torch.logsumexp(bucket.float(), -1)
    assert torch.allclose(lse_d, lse_b, atol=1e-5), "hence the same normaliser, the same loss"


# ── the key the pre-v5e source groups by is the K it assembles ───────────────────────────────────

class _Reader:
    """Twelve examples; example `i` has `i` gold premises (deps), so the raise is exercised."""

    decls = [f"t{i}" for i in range(12)]

    class manifest:  # noqa: N801
        class geometry:  # noqa: N801
            vocab_size = 100

    def __len__(self):
        return 12

    def example(self, i):
        return {"decl": f"t{i}", "target": [1], "proof": [2], "premises": [], "spans": None}


def test_final_k_is_choose_k_raised_by_the_datasets_own_gold_count():
    from scmd.common.schemas import K_CHOICES
    from scmd.data.assemble import choose_k, raised_k
    from scmd.data.dataset import EpochSpec, ScmdDataset
    from scmd.train.run import ShardSource

    deps = {f"t{i}": [f"p{j}" for j in range(3 * i)] for i in range(12)}
    ds = ScmdDataset(_Reader(), pools=None, slot_tokens={}, deps_by_decl=deps, names=None,
                     spec=EpochSpec(4, 0, 10))
    src = ShardSource(ds, k_bucket=True)
    for row in range(12):
        for epoch in (0, 3):
            k = choose_k(4, epoch, row, K_CHOICES)
            assert src.final_k(epoch, row) == raised_k(k, 3 * row)
    assert src.final_k(0, 11) >= 33, "33 gold premises raise K to a bucket that holds them"


def test_final_k_refuses_an_ablation_whose_k_depends_on_the_rewrite():
    from scmd.data.dataset import EpochSpec, ScmdDataset
    from scmd.train.run import RunError, ShardSource

    ds = ScmdDataset(_Reader(), pools=None, slot_tokens={}, deps_by_decl={}, names=None,
                     spec=EpochSpec(0, 0, 10), ablation=object())
    with pytest.raises(RunError, match="ablation"):
        ShardSource(ds, k_bucket=True).final_k(0, 1)


def test_a_bucketed_shard_source_reports_each_batchs_k_and_a_dense_one_reports_nothing():
    """What `Runner.step_row` prices a bucketed step by: each batch's premise axis. A dense source
    reports nothing, so its MFU is the `k_max` count exactly as before."""
    from scmd.train.run import ShardSource

    class _DS:
        items = {0: _assembled(8), 1: _assembled(8), 2: _assembled(16)}

        def __len__(self):
            return 3

        def __getitem__(self, i):
            return self.items[i]

    src = ShardSource(_DS(), k_bucket=True)
    src([0, 1])
    src([2])
    assert src.drain_shapes() == [(8, 2), (16, 1)] and src.drain_shapes() == []
    dense = ShardSource(_DS())
    dense([0, 1])
    assert dense.drain_shapes() == []
