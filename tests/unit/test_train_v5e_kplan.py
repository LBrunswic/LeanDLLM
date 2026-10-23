"""The K-bucket key is the load's PLAN, never its fill (WP-M V04-01), on the hand-built view of
`test_train_v5e.py`, CPU.

`IndexStream.set_epoch` asks `V5eSource.final_k` for every row of the universe at every epoch
start, synchronously, with the card leased and idle. `final_k` ran the whole assembly — the plan,
then the injection, the target and slot-view fill and the proof holes — and kept only `.k`, which
`assemble` copies from its plan (`AssembledV5e.k = plan.k`). So the bucket is the plan's
(`V5eAssembler.k_of`) by construction, and the fill was paid for nothing, every epoch (V04 measured
~1 ms/row against ~0.2 for the plan on the v6 encode view: 8-11 min per 552,219-row pass). Asserted:

  * `final_k` is `k_of` and fills nothing: with the fill trapped, every row still gets its bucket,
    both buckets occur, no load is counted, and the trap fires at the row's BATCH — the one
    behavioural difference (a row whose fill would raise now raises when it is served, not at
    `set_epoch`);
  * the bucketed order and `sampler_index_sha256` are the full assembly's, epoch for epoch: the
    change is function-preserving (green before and after the fix; the real-view half is the
    B13 probe over 3,000+ encode-view rows, at H and at the fix, in two processes).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_train_v5e as TV  # noqa: E402
from scmd.model.scmd import TIERS  # noqa: E402
from scmd.train import v5e as V  # noqa: E402
from scmd.train.loop import IndexStream  # noqa: E402


@pytest.fixture(autouse=True)
def _tiers(monkeypatch):
    monkeypatch.setitem(TIERS, "t_v5e", TV.T_NONE)
    monkeypatch.setitem(V.ARM_OF_TIER, "t_v5e", "none")
    torch.set_num_threads(1)


@pytest.fixture
def view(tmp_path):
    TV.build_view(tmp_path / "v")
    TV.write_cores(tmp_path / "cores")
    return tmp_path


class Filled(Exception):
    """The trap: a stream was filled."""


def _trap_the_fill(src, monkeypatch) -> None:
    def no_fill(*a, **kw):
        raise Filled("a stream was filled: the K bucket is the load's plan (`k_of`); the fill is "
                     "the batch's cost, never the bucketing pass's")
    monkeypatch.setattr(src.asm, "_fill_reads", no_fill)


def test_final_k_is_the_plan_and_never_fills(view, monkeypatch):
    src = TV._source(view)
    _trap_the_fill(src, monkeypatch)
    n0 = src.asm.stats["examples"]
    ks = set()
    for e in (0, 1):
        for i in src.universe:
            k = src.final_k(e, i)
            assert k == src.asm.k_of(i, seed=src.seed, epoch=e)
            ks.add(k)
    assert ks == {16, 32}
    # the bucketing pass is a whole epoch of `final_k`, and it assembles nothing either
    s = IndexStream(src.n_examples, run_seed=3, epoch=1, universe=src.universe,
                    bucket_of=src.final_k, micro_batch=4)
    assert src.asm.stats["examples"] == n0, "no load was assembled to key the stream"
    src.set_epoch(1)
    with pytest.raises(Filled):                     # the fill runs where it is used: the batch
        src(list(s.take(4)))


@pytest.mark.parametrize("micro_batch", [4, 8])
def test_the_bucketed_order_is_unchanged(view, micro_batch):
    src = TV._source(view)

    def full(e, r):                                 # the rule as it was: the whole assembly's k
        return int(src.assemble(r, epoch=e).k)

    kw = dict(run_seed=3, epoch=0, universe=src.universe, micro_batch=micro_batch)
    plan, ref = (IndexStream(src.n_examples, bucket_of=f, **kw) for f in (src.final_k, full))
    bare = IndexStream(src.n_examples, run_seed=3, epoch=0, universe=src.universe)
    for _ in range(3):
        assert plan.index_sha256 == ref.index_sha256
        order = plan.take(src.n_examples)
        assert order == ref.take(src.n_examples)
        assert order != bare.take(src.n_examples), "the bucketing reorders this view's epoch"
        for s in (plan, ref, bare):
            s.next_epoch()
