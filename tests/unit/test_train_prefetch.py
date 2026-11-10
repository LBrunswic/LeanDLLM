"""`scmd.train.prefetch` — A6's micro-batches assembled ahead in a forked pool, changing no value.

Asserted, on the hand-built DV view of `test_train_dv_source.py`:
  * `IndexStream.upcoming` is exactly what the next `take`s return, and moves nothing;
  * over a whole K-bucketed epoch, an epoch switch, a cursor jump and a retried micro-batch, the
    prefetched batches are the inline source's tensor for tensor, and the stats, shapes and canvases
    are the inline ones (the prefetch's own hit/miss counters aside) — with hits, so the pool ran;
  * `wrap` leaves the source alone when it cannot be prefetched or `SCMD_BATCH_WORKERS=0`;
  * (`cpu_int`) a real `build_runner` trained with the pool and without it ends with the same loss
    at every step and the same parameters, bit for bit.
"""
from __future__ import annotations

import math
from collections import Counter

import pytest

torch = pytest.importorskip("torch")

import test_train_dv_source as TDS  # noqa: E402
import test_train_v5e as TV  # noqa: E402

from scmd.train import dv_source as DS  # noqa: E402
from scmd.train import prefetch as PF  # noqa: E402
from scmd.train.loop import IndexStream  # noqa: E402

PREFETCH_KEYS = {"batch_prefetch_hit", "batch_prefetch_miss"}


@pytest.fixture(autouse=True)
def _dv(monkeypatch):
    from scmd.model.scmd import TIERS
    monkeypatch.setitem(TIERS, "t_dv", TDS.T_DV)
    monkeypatch.setitem(TIERS, "t_v5e", TV.T_NONE)
    monkeypatch.setattr(DS, "artifact_is_dynamic", lambda art: True)
    import scmd.data.view.allocate as A
    monkeypatch.setattr(A, "tokens_for", lambda shard, artifact: TDS.NO_LOCALS)
    torch.set_num_threads(1)


@pytest.fixture
def dvview(tmp_path):
    root = TDS.add_dv_table(TV.build_view(tmp_path / "v", v6_slices=True))
    return tmp_path, root


def _stream(src, mb):
    s = IndexStream(src.n_examples, run_seed=1, universe=src.universe, bucket_of=src.final_k, micro_batch=mb)
    s.on_epoch_start.append(src.set_epoch)
    s.set_epoch(0)
    return s


def _same(a, b):
    assert set(a) == set(b)
    for k in a:
        if isinstance(a[k], torch.Tensor):
            assert a[k].dtype == b[k].dtype and torch.equal(a[k], b[k]), k
        else:
            assert a[k] == b[k], k


def _stats(src):
    return Counter({k: v for k, v in src.stats.items() if k not in PREFETCH_KEYS})


def test_upcoming_is_the_next_takes_and_moves_nothing():
    s = IndexStream(23, run_seed=3, epoch=0)
    ahead = s.upcoming(4, 5)
    assert s.cursor == 0 and len(ahead) == 4
    assert [s.take(5) for _ in range(4)] == ahead
    assert s.upcoming(9, 5) == [tuple(s._index[20:23])], "never crosses the epoch boundary"
    s.take(5)
    assert s.upcoming(3, 5) == []


def test_the_prefetched_batches_are_the_inline_ones(dvview):
    tmp, _ = dvview
    mb = 4
    src, ref = TDS._src(tmp, k_bucket=True, len_bucket=True), TDS._src(tmp, k_bucket=True, len_bucket=True)
    stream = _stream(src, mb)
    ref.set_epoch(0)
    pf = PF.BatchPrefetcher(src, stream, micro_batch=mb, workers=2, depth=3)
    try:
        def step(idx):
            _same(pf(idx), ref(idx))

        for epoch in (0, 1):
            if epoch:
                stream.set_epoch(1)
                ref.set_epoch(1)
            while not stream.exhausted:
                step(stream.take(mb))
        # a resumed cursor: the guesses made before the jump are stale and every one is a miss
        stream.set_epoch(0)
        ref.set_epoch(0)
        step(stream.take(mb))
        stream._cursor = 2 * mb + 1
        idx = stream.take(mb)
        step(idx)
        step(idx)                                   # a retried micro-batch: the inline call again
        assert pf.n_hit > 0 and pf.n_miss >= 3
        assert src.stats["batch_prefetch_hit"] == pf.n_hit
        assert _stats(src) == _stats(ref)
        assert src.drain_shapes() == ref.drain_shapes()
        assert src.drain_canvases() == ref.drain_canvases()
    finally:
        pf.close()


def test_a_worker_that_raises_falls_back_to_the_inline_call(dvview, monkeypatch):
    tmp, _ = dvview
    src = TDS._src(tmp)
    stream = _stream(src, 4)
    pf = PF.BatchPrefetcher(src, stream, micro_batch=4, workers=1, depth=2)
    try:
        pf(stream.take(4))
        monkeypatch.setattr(PF, "_child", lambda args: (_ for _ in ()).throw(RuntimeError("boom")))
        pf.close()
        idx = stream.take(4)
        out = pf(idx)
        _same(out, TDS._src(tmp)(idx))
    finally:
        pf.close()


def test_wrap_leaves_a_source_alone_when_it_cannot_prefetch(dvview, monkeypatch):
    tmp, _ = dvview
    src = TDS._src(tmp)
    stream = _stream(src, 4)
    monkeypatch.setenv(PF.ENV, "0")
    assert PF.wrap(src, stream, micro_batch=4) is src
    monkeypatch.setenv(PF.ENV, "2")
    w = PF.wrap(src, stream, micro_batch=4)
    try:
        assert isinstance(w, PF.BatchPrefetcher) and w.workers == 2
    finally:
        w.close()

    class Plain:
        def __call__(self, idx):
            return idx
    assert PF.wrap(Plain(), stream, micro_batch=4, workers=2).__class__ is Plain


@pytest.mark.cpu_int
def test_a_run_with_the_pool_is_the_run_without_it_bit_for_bit(tmp_path, monkeypatch):
    """`build_runner` twice on the DV view, K- and length-bucketed, 12 steps across an epoch boundary
    (36 rows / 8 per step): the same loss at every step and the same parameters and EMA, bitwise."""
    from scmd.train import metrics as M
    from scmd.train import run as R

    cfg = TV._testbox(tmp_path, monkeypatch)
    TDS.add_dv_table(TV.build_view(cfg.shard_root / TDS.SHARD, v6_slices=True))
    spec = TDS._run_spec(36, k_bucket=True, len_bucket=True)
    got = {}
    for workers in ("0", "2"):
        monkeypatch.setenv(PF.ENV, workers)
        torch.manual_seed(0)
        store = M.MetricStore.for_host(cfg)
        try:
            runner = R.build_runner(spec, cfg, store=store, take_lease=False, supervise=False,
                                    run_id=f"pf-{workers}")
            mb = runner.trainer.make_batch
            assert isinstance(mb, PF.BatchPrefetcher) == (workers == "2")
            losses = [runner.trainer.run_step().loss for _ in range(12)]
            assert all(math.isfinite(x) for x in losses)
            params = {k: v.detach().clone() for k, v in runner.trainer.model.state_dict().items()}
            ema = {k: v.detach().clone() for k, v in runner.trainer.ema.state_dict().items()
                   if isinstance(v, torch.Tensor)}
            got[workers] = (losses, params, ema, _stats(runner.source),
                            runner.source.stats.get("batch_prefetch_hit", 0))
            if isinstance(mb, PF.BatchPrefetcher):
                mb.close()
        finally:
            store.close()
    (l0, p0, e0, s0, h0), (l2, p2, e2, s2, h2) = got["0"], got["2"]
    assert l0 == l2
    assert set(p0) == set(p2) and all(torch.equal(p0[k], p2[k]) for k in p0)
    assert set(e0) == set(e2) and all(torch.equal(e0[k], e2[k]) for k in e0)
    assert s0 == s2 and h0 == 0 and h2 > 0
