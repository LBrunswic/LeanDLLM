"""Training micro-batches assembled AHEAD, in a forked worker pool — A6's CPU half off the step.

WHY. `Trainer._micro_loss` calls `make_batch(idx)` inline, so a micro-batch's CPU assembly is serial
with the GPU's work on it. For the flat arms that is ~11 ms per 8-row micro-batch and nobody minded.
For A6 (`scmd.train.dv_source.DvSource`) it is 153 ms median, 215 p90 — `serve` (the allocator's
per-row serialisation) 68 ms and `collate_dv` 85 ms, one node1 CPU, 2026-11-10,
`/data/scmd/scratch/v6/science/a6-vram/assembly_rate.json` — i.e. ~1.2 s of CPU per 64-row step
before the card does anything, which put A6's 751,140-step trunk near three weeks.

WHAT CHANGES AND WHAT CANNOT — `scmd.train.buckets`' argument, for batches. A source that offers
`assemble_cpu(indices, epoch=...)` (pure in `(seed, epoch, indices)`, touching no state of the source)
and `finish(assembled)` (the parent's half: the `stats` counts, the recorded shapes and canvases, the
device move — `__call__`'s side effects in `__call__`'s order) is wrapped here. The wrapper reads the
stream's NEXT micro-batches (`IndexStream.upcoming`) and starts their assembly in the pool; when the
trainer then asks for `idx`, a finished assembly of exactly `(epoch, idx)` is handed to `finish`, and
anything else — a miss, a stale epoch, a resumed cursor, a retried micro-batch, a worker that raised —
is assembled INLINE, the path it replaces. So no computed value depends on whether the prefetch hit:
the batch bytes, the stats, the step's order and its digest are the inline ones
(`tests/unit/test_train_prefetch.py` compares a run with and without it, parameter for parameter).
Only WHEN the CPU work happens moves.

THE POOL. `fork`, created lazily at the first call (the trainer's first micro-batch), as PyTorch's own
`DataLoader` workers are; children run the source's CPU assembly only and never touch CUDA, each
pinned to one torch thread. Results come back as CPU tensors through `torch.multiprocessing`'s shared
memory, so the parent does not re-pickle a batch. At most `depth` assemblies are in flight.

THE KNOB IS NOT RUN IDENTITY: `SCMD_BATCH_WORKERS` (unset: `min(4, usable CPUs - 1)`; `0`: off, the
source is used unwrapped), never a config key, because it changes no computed value and must not move
any `config_hash`. Hits and misses are booked in the source's `stats` (`batch_prefetch_hit` /
`batch_prefetch_miss`), so a run record shows whether the look-ahead kept up.
"""

from __future__ import annotations

import os
from typing import Any, Callable, Sequence

ENV = "SCMD_BATCH_WORKERS"
#: Default worker ceiling: A6's 153 ms per micro-batch against a few hundred ms of GPU work per
#: micro-batch needs two or three; four leaves headroom for a slower host CPU.
MAX_DEFAULT_WORKERS = 4

_CHILD_SRC: Any = None


def default_workers() -> int:
    raw = os.environ.get(ENV)
    if raw is not None and raw.strip() != "":
        return max(0, int(raw))
    try:
        cpus = len(os.sched_getaffinity(0))
    except AttributeError:                          # pragma: no cover - non-Linux
        cpus = os.cpu_count() or 1
    return max(0, min(MAX_DEFAULT_WORKERS, cpus - 1))


def _init_child() -> None:
    import sys
    torch = sys.modules.get("torch")
    if torch is not None:
        torch.set_num_threads(1)


def _child(args: tuple[int, tuple[int, ...]]) -> Any:
    epoch, idx = args
    assert _CHILD_SRC is not None
    return _CHILD_SRC.assemble_cpu(list(idx), epoch=int(epoch))


def supports(source: Any) -> bool:
    return callable(getattr(source, "assemble_cpu", None)) and callable(getattr(source, "finish", None))


class BatchPrefetcher:
    """`make_batch(idx)` for `source`, with `stream`'s next micro-batches assembled ahead."""

    def __init__(self, source: Any, stream: Any, *, micro_batch: int, workers: int,
                 depth: int | None = None, epoch_of: Callable[[], int] | None = None) -> None:
        if not supports(source):
            raise TypeError(f"{type(source).__name__} has no assemble_cpu/finish pair to prefetch")
        if workers <= 0 or micro_batch <= 0:
            raise ValueError("a prefetcher needs workers > 0 and micro_batch > 0")
        self.source = source
        self.stream = stream
        self.micro_batch = int(micro_batch)
        self.workers = int(workers)
        self.depth = int(depth) if depth is not None else 2 * self.workers
        #: the epoch the INLINE call would assemble at — the source's own (`set_epoch` follows the
        #: stream's `on_epoch_start`)
        self.epoch_of = epoch_of or (lambda: int(source.ds.epoch))
        self._pool: Any = None
        self._pending: dict[tuple[int, tuple[int, ...]], Any] = {}
        self.n_hit = 0
        self.n_miss = 0

    # ── the pool ─────────────────────────────────────────────────────────────────────────────────
    def _get_pool(self) -> Any:
        global _CHILD_SRC
        if self._pool is None:
            import torch.multiprocessing as tmp     # registers the shared-memory tensor reductions

            _CHILD_SRC = self.source
            self._pool = tmp.get_context("fork").Pool(self.workers, initializer=_init_child)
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

    # ── the look-ahead ───────────────────────────────────────────────────────────────────────────
    def _refill(self, epoch: int) -> None:
        upcoming = getattr(self.stream, "upcoming", None)
        if upcoming is None:
            return
        want = [(epoch, tuple(int(i) for i in t)) for t in upcoming(self.depth, self.micro_batch)]
        keep = set(want)
        for k in [k for k in self._pending if k not in keep]:
            del self._pending[k]                    # stale: another epoch, or a cursor that moved
        pool = None
        for k in want:
            if k not in self._pending:
                pool = pool or self._get_pool()
                self._pending[k] = pool.apply_async(_child, (k,))

    def __call__(self, indices: Sequence[int]) -> Any:
        idx = tuple(int(i) for i in indices)
        epoch = self.epoch_of()
        res = self._pending.pop((epoch, idx), None)
        a = None
        if res is not None:
            try:
                a = res.get()
            except Exception:                       # noqa: BLE001 - the inline call re-raises it
                a = None
        if a is None:
            self.n_miss += 1
            self.source.stats["batch_prefetch_miss"] += 1
            a = self.source.assemble_cpu(list(idx), epoch=epoch)
        else:
            self.n_hit += 1
            self.source.stats["batch_prefetch_hit"] += 1
        self._refill(epoch)
        return self.source.finish(a)


def wrap(source: Any, stream: Any, *, micro_batch: int, workers: int | None = None) -> Any:
    """`source` itself when it cannot be prefetched or `SCMD_BATCH_WORKERS` is 0; else the wrapper."""
    w = default_workers() if workers is None else int(workers)
    if w <= 0 or not supports(source) or not callable(getattr(stream, "upcoming", None)):
        return source
    return BatchPrefetcher(source, stream, micro_batch=micro_batch, workers=w)
