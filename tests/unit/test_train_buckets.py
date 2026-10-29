"""`EpochBuckets` moves WHEN an epoch's K-bucket keys are computed and nothing else: a forked pool
and a one-epoch look-ahead give the serial keys, the serial order and the serial digest."""
from __future__ import annotations

import hashlib

import pytest

from scmd.train.buckets import ENV, EpochBuckets, default_workers
from scmd.train.loop import IndexStream


def _k(epoch: int, row: int) -> int:
    h = hashlib.sha256(f"{epoch}/{row}".encode()).digest()
    return (16, 32, 64, 128)[h[0] % 4]


def test_the_pool_gives_the_serial_keys_in_the_callers_order():
    rows = list(range(5_000))[::-1]
    eb = EpochBuckets(_k, workers=2)
    try:
        assert eb.many(3, rows) == [_k(3, r) for r in rows]
        assert eb.n_parallel_epochs == 1
        assert eb(3, 17) == _k(3, 17) and eb(9, 17) == _k(9, 17)   # cached and uncached scalar
    finally:
        eb.close()


@pytest.mark.parametrize("workers", [0, 2])
def test_the_stream_order_and_digest_are_the_serial_ones_across_epochs(workers):
    universe = list(range(0, 9_000, 3))
    kw = dict(run_seed=7, universe=universe, micro_batch=8)
    eb = EpochBuckets(_k, workers=workers)
    try:
        a = IndexStream(len(universe), epoch=0, bucket_of=eb, **kw)
        b = IndexStream(len(universe), epoch=0, bucket_of=_k, **kw)
        for e in range(3):
            if e:
                a.next_epoch()
                b.next_epoch()
            assert a._index == b._index and a.index_sha256 == b.index_sha256, e
        # with a pool, epochs 1 and 2 were started ahead and collected, not computed at the start
        assert eb.n_prefetched_hits == (2 if workers else 0)
    finally:
        eb.close()


def test_the_worker_count_is_the_environment_s_and_small_epochs_stay_in_process(monkeypatch):
    monkeypatch.delenv(ENV, raising=False)
    assert default_workers(100) == 0
    assert default_workers(600_000) >= 0
    monkeypatch.setenv(ENV, "0")
    assert default_workers(600_000) == 0
    monkeypatch.setenv(ENV, "3")
    assert default_workers(10) == 3
