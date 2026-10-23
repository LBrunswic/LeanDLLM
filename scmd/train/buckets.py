"""K-bucket keys for a whole epoch, computed in a forked worker pool and one epoch ahead.

WHY. `IndexStream.set_epoch` keys every row of the epoch by `source.final_k(epoch, row)`, which IS the
assembly run once more (`scmd.train.v5e.V5eSource.final_k`: no cheaper copy of the rule is the same
rule). On the v6 encode view that is 552,219 assemblies at ~650 rows/s, single-threaded, before the
epoch's first step: ~14 minutes per epoch, ~20 hours of an 88-epoch pilot with the card idle (WP-L's
real-view smoke, 2026-10-23).

WHAT CHANGES AND WHAT CANNOT. The keys are a pure function of `(seed, epoch, row)`, so computing them
in another process, in another order, or earlier changes no key: the epoch's order, its digest and
bitwise resume are exactly the serial ones (`test_train_buckets.py` compares them). Only WHEN the
keys are computed moves:

  * `many(epoch, rows)` computes the missing keys in a `fork` pool (children assemble on the CPU and
    touch no CUDA state; the parent's memmaps and tables are inherited, nothing is pickled but row
    ids and ints), and
  * `prefetch(epoch, rows)` starts the NEXT epoch's keys asynchronously right after an epoch is
    built, so from epoch 1 on the keys are ready when the epoch starts.

FORK, ONCE, EARLY. The pool is forked the first time an epoch is keyed — `build_runner` builds the
stream at epoch 0, before the supervisor's thread starts — and is never forked again (no
`maxtasksperchild`). Python warns that forking a multi-threaded process may deadlock the child; the
threads alive then are torch's intra-op pool, which the child never enters (`_init_child` pins it to
one thread and assembly is numpy over memmaps), the same position PyTorch's own `DataLoader` workers
are in. A child that did hang would hang `many`, visibly, at an epoch start: not a silent change.

THE KNOB IS NOT RUN IDENTITY. The worker count comes from the environment (`SCMD_BUCKET_WORKERS`),
not the config, because it changes no computed value and must not move any `config_hash`. Unset, it
is `min(8, usable CPUs)` for a universe of at least `PARALLEL_MIN_ROWS` rows and serial below that
(tests and smoke views stay in-process). `0` forces serial.
"""

from __future__ import annotations

import multiprocessing as mp
import os
from typing import Any, Callable, Sequence

#: Below this many rows an epoch is keyed in-process: a pool costs more than it saves.
PARALLEL_MIN_ROWS = 20_000
#: Rows per task handed to a worker.
CHUNK = 2_000
ENV = "SCMD_BUCKET_WORKERS"

# The forked children read the bucket function from here (set in the parent before the fork).
_CHILD_FN: Callable[[int, int], int] | None = None


def _init_child() -> None:
    """A forked child assembles rows on the CPU and nothing else: one torch thread, so it never
    starts an intra-op pool inherited half-initialised from the parent."""
    import sys
    torch = sys.modules.get("torch")
    if torch is not None:
        torch.set_num_threads(1)


def _child(args: tuple[int, Sequence[int]]) -> list[int]:
    epoch, rows = args
    assert _CHILD_FN is not None
    return [int(_CHILD_FN(epoch, int(r))) for r in rows]


def default_workers(n_rows: int) -> int:
    raw = os.environ.get(ENV)
    if raw is not None and raw.strip() != "":
        return max(0, int(raw))
    if n_rows < PARALLEL_MIN_ROWS:
        return 0
    try:
        cpus = len(os.sched_getaffinity(0))
    except AttributeError:                          # pragma: no cover - non-Linux
        cpus = os.cpu_count() or 1
    return max(0, min(8, cpus - 1))


class EpochBuckets:
    """`bucket_of(epoch, row)` with a batch form (`many`) and look-ahead (`prefetch`).

    Callable exactly like the function it wraps, so a consumer that only knows the scalar form gets
    the scalar form. Keeps the keys of at most two epochs."""

    def __init__(self, fn: Callable[[int, int], int], *, workers: int | None = None) -> None:
        self.fn = fn
        self.workers = workers                      # None: decided per call from the row count
        self._keys: dict[int, dict[int, int]] = {}
        self._pending: dict[int, tuple[list[int], Any]] = {}
        self._pool: Any = None
        self.n_parallel_epochs = 0
        self.n_prefetched_hits = 0

    def __call__(self, epoch: int, row: int) -> int:
        got = self._keys.get(int(epoch), {}).get(int(row))
        return int(self.fn(int(epoch), int(row))) if got is None else got

    # ── the pool ─────────────────────────────────────────────────────────────────────────────────
    def _workers_for(self, n: int) -> int:
        return default_workers(n) if self.workers is None else int(self.workers)

    def _get_pool(self, workers: int) -> Any:
        global _CHILD_FN
        if self._pool is None:
            _CHILD_FN = self.fn
            self._pool = mp.get_context("fork").Pool(workers, initializer=_init_child)
        return self._pool

    def close(self) -> None:
        if self._pool is not None:
            self._pool.terminate()
            self._pool = None
        self._pending.clear()

    def __del__(self) -> None:                      # pragma: no cover - interpreter teardown
        try:
            self.close()
        except Exception:                           # noqa: BLE001
            pass

    # ── keys ─────────────────────────────────────────────────────────────────────────────────────
    def _collect(self, epoch: int) -> None:
        pend = self._pending.pop(epoch, None)
        if pend is None:
            return
        rows, res = pend
        keys = [k for part in res.get() for k in part]
        self._keys.setdefault(epoch, {}).update(zip(rows, keys))
        self.n_prefetched_hits += 1

    def _trim(self, keep: int) -> None:
        for e in [e for e in self._keys if e not in (keep, keep + 1)]:
            del self._keys[e]

    def many(self, epoch: int, rows: Sequence[int]) -> list[int]:
        epoch = int(epoch)
        self._collect(epoch)
        have = self._keys.setdefault(epoch, {})
        missing = [int(r) for r in rows if int(r) not in have]
        if missing:
            w = self._workers_for(len(missing))
            if w > 0:
                pool = self._get_pool(w)
                chunks = [(epoch, missing[i:i + CHUNK]) for i in range(0, len(missing), CHUNK)]
                keys = [k for part in pool.map(_child, chunks) for k in part]
                self.n_parallel_epochs += 1
            else:
                keys = [int(self.fn(epoch, r)) for r in missing]
            have.update(zip(missing, keys))
        self._trim(epoch)
        return [have[int(r)] for r in rows]

    def prefetch(self, epoch: int, rows: Sequence[int]) -> bool:
        """Start `epoch`'s keys in the pool, asynchronously. False (and nothing started) when the
        keying would be serial: an in-process look-ahead would only move the cost, not hide it."""
        epoch = int(epoch)
        if epoch in self._pending or epoch in self._keys:
            return False
        rows = [int(r) for r in rows]
        w = self._workers_for(len(rows))
        if w <= 0:
            return False
        pool = self._get_pool(w)
        chunks = [(epoch, rows[i:i + CHUNK]) for i in range(0, len(rows), CHUNK)]
        self._pending[epoch] = (rows, pool.map_async(_child, chunks))
        return True
