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


# ── the per-run key cache (2026-11-12: A6's relaunch keyed two epochs before its first step) ─────────

class _Counted:
    def __init__(self):
        self.n = 0

    def __call__(self, epoch, row):
        self.n += 1
        return _k(epoch, row)


def test_a_relaunch_reads_the_epochs_an_earlier_process_keyed_and_calls_the_rule_for_none(tmp_path):
    rows = list(range(3_000))[::-1]
    first = _Counted()
    a = EpochBuckets(first, workers=0, cache_dir=tmp_path / "bk", cache_key="K")
    assert a.many(4, rows) == [_k(4, r) for r in rows] and first.n == len(rows) and a.n_cache_writes == 1
    again = _Counted()
    b = EpochBuckets(again, workers=0, cache_dir=tmp_path / "bk", cache_key="K")
    assert b.many(4, rows) == [_k(4, r) for r in rows]
    assert again.n == 0 and b.n_cache_hits == 1, "the second process recomputed what was on disk"
    assert not b.prefetch(4, rows), "an epoch already in memory is not prefetched again"


def test_another_key_a_damaged_file_or_missing_rows_are_recomputed_never_trusted(tmp_path):
    rows = list(range(2_000))
    EpochBuckets(_k, workers=0, cache_dir=tmp_path / "bk", cache_key="K").many(1, rows)
    for key, damage in (("OTHER", None), ("K", "torn"), ("K", "rows")):
        p = tmp_path / "bk" / "e0001.json"
        if damage == "torn":
            p.write_text(p.read_text()[:100])
        c = _Counted()
        eb = EpochBuckets(c, workers=0, cache_dir=tmp_path / "bk", cache_key=key)
        ask = rows + [10_001] if damage == "rows" else rows
        assert eb.many(1, ask) == [_k(1, r) for r in ask]
        assert c.n == len(ask) and eb.n_cache_hits == 0, (key, damage)


def test_a_prefetched_epoch_is_written_when_collected_and_old_epochs_are_pruned(tmp_path):
    from scmd.train import buckets as B

    rows = list(range(4_000))
    eb = EpochBuckets(_k, workers=2, cache_dir=tmp_path / "bk", cache_key="K")
    try:
        for e in range(5):
            eb.many(e, rows)
            assert eb.prefetch(e + 1, rows)
        eb.many(5, rows)
    finally:
        eb.close()
    files = sorted(p.name for p in (tmp_path / "bk").glob("e*.json"))
    assert files == [f"e{e:04d}.json" for e in (0, 3, 4, 5)] and B.CACHE_KEEP == 3, \
        "the newest three, and epoch 0, which every relaunch keys while the runner is built"
    c = _Counted()
    assert EpochBuckets(c, workers=0, cache_dir=tmp_path / "bk", cache_key="K").many(5, rows) == [_k(5, r) for r in rows]
    assert c.n == 0


def test_the_stream_digest_is_the_same_with_the_cache_cold_and_warm(tmp_path):
    universe = list(range(0, 6_000, 3))
    kw = dict(run_seed=11, universe=universe, micro_batch=8)
    digests = []
    for _ in range(2):                          # cold, then warm (a relaunch)
        eb = EpochBuckets(_k, workers=0, cache_dir=tmp_path / "bk", cache_key="K")
        s = IndexStream(len(universe), epoch=0, bucket_of=eb, **kw)
        s.set_epoch(2)
        digests.append((s.index_sha256, eb.n_cache_hits))
    ref = IndexStream(len(universe), epoch=2, bucket_of=_k, **kw).index_sha256
    assert digests[0][0] == digests[1][0] == ref
    assert digests[0][1] == 0 and digests[1][1] >= 1


def test_a_cache_needs_both_a_directory_and_a_key(tmp_path):
    with pytest.raises(ValueError):
        EpochBuckets(_k, cache_dir=tmp_path)
