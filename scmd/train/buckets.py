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

THE KEYS ARE CACHED IN THE RUN'S DIRECTORY (`cache_dir`, 2026-11-12). A6's bucket rule IS its full
per-row assembly (~108 rows/s per worker), so keying one epoch of its 534,139 rows is ~10 min at 8
workers on ws-rtx5080-top — and a relaunch keyed TWO before its first step (epoch 0 while the runner
is built, then the checkpoint's epoch at resume): A6's 2026-11-11 relaunch spent 43 min from `start`
to its first step, on a host that rebooted twice that day. Each epoch's keys are written atomically to
`<run dir>/bucket_keys/e<epoch>.json` once computed, under a `cache_key` the run derives from what the
keys are a function of (the view, the run seed, the universe, the source's capacity, and the source
files the rule runs through); a file whose key, epoch or rows disagree is ignored and recomputed, never
trusted. It changes no key, so no order: and `IndexStream.load_position` already re-derives the
resumed epoch's digest against the checkpoint's, so a cache that were somehow wrong would be refused
at resume, not trained on. At most `CACHE_KEEP` epochs are kept per run, plus epoch 0, which every
relaunch keys while the runner is built.

THE KNOB IS NOT RUN IDENTITY. The worker count comes from the environment (`SCMD_BUCKET_WORKERS`),
not the config, because it changes no computed value and must not move any `config_hash`. Unset, it
is `min(8, usable CPUs)` for a universe of at least `PARALLEL_MIN_ROWS` rows and serial below that
(tests and smoke views stay in-process). `0` forces serial.
"""

from __future__ import annotations

import json
import multiprocessing as mp
import os
from pathlib import Path
from typing import Any, Callable, Sequence

#: Below this many rows an epoch is keyed in-process: a pool costs more than it saves.
PARALLEL_MIN_ROWS = 20_000
#: Rows per task handed to a worker.
CHUNK = 2_000
ENV = "SCMD_BUCKET_WORKERS"
#: Epoch key files kept per run (`cache_dir`): the current epoch, the prefetched next one, one spare.
CACHE_KEEP = 3
CACHE_FORMAT = "scmd-bucket-keys/1"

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

    def __init__(self, fn: Callable[[int, int], int], *, workers: int | None = None,
                 cache_dir: str | Path | None = None, cache_key: str | None = None) -> None:
        if (cache_dir is None) != (cache_key is None):
            raise ValueError("a bucket-key cache needs both a directory and the key its files are valid for")
        self.fn = fn
        self.workers = workers                      # None: decided per call from the row count
        self._keys: dict[int, dict[int, int]] = {}
        self._pending: dict[int, tuple[list[int], Any]] = {}
        self._pool: Any = None
        self.n_parallel_epochs = 0
        self.n_prefetched_hits = 0
        self.cache_dir = Path(cache_dir) if cache_dir is not None else None
        self.cache_key = cache_key
        self.n_cache_hits = 0
        self.n_cache_writes = 0

    # ── the on-disk cache ────────────────────────────────────────────────────────────────────────
    def _cache_path(self, epoch: int) -> Path:
        assert self.cache_dir is not None
        return self.cache_dir / f"e{int(epoch):04d}.json"

    def _cache_read(self, epoch: int, rows: Sequence[int]) -> bool:
        """Load `epoch`'s cached keys into memory when the file is this run's (format, key, epoch) and
        covers every row asked for. Anything else — absent, another key, a torn or damaged file — is
        ignored: the keys are recomputed exactly as without a cache."""
        if self.cache_dir is None:
            return False
        try:
            doc = json.loads(self._cache_path(epoch).read_text(encoding="utf-8"))
            if (doc.get("format") != CACHE_FORMAT or doc.get("cache_key") != self.cache_key
                    or int(doc.get("epoch", -1)) != int(epoch)):
                return False
            got = dict(zip((int(r) for r in doc["rows"]), (int(k) for k in doc["keys"])))
        except (OSError, ValueError, KeyError, TypeError):
            return False
        if any(int(r) not in got for r in rows):
            return False
        self._keys.setdefault(int(epoch), {}).update(got)
        self.n_cache_hits += 1
        return True

    def _cache_write(self, epoch: int) -> None:
        if self.cache_dir is None or int(epoch) not in self._keys:
            return
        have = self._keys[int(epoch)]
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            p = self._cache_path(epoch)
            tmp = p.with_name(p.name + f".tmp{os.getpid()}")
            tmp.write_text(json.dumps({"format": CACHE_FORMAT, "cache_key": self.cache_key,
                                       "epoch": int(epoch), "rows": list(have),
                                       "keys": [have[r] for r in have]}), encoding="utf-8")
            os.replace(tmp, p)
            self.n_cache_writes += 1
            # epoch 0 is never pruned: the runner keys it while it is built, before it knows whether a
            # resume will follow, so every relaunch asks for it again
            files = sorted(f for f in self.cache_dir.glob("e*.json") if f.name != "e0000.json")
            for old in files[:-CACHE_KEEP]:
                if old != p:
                    old.unlink(missing_ok=True)
        except OSError:
            pass                                    # a cache that cannot be written is only slower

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
        self._cache_write(epoch)

    def _trim(self, keep: int) -> None:
        for e in [e for e in self._keys if e not in (keep, keep + 1)]:
            del self._keys[e]

    def many(self, epoch: int, rows: Sequence[int]) -> list[int]:
        epoch = int(epoch)
        self._collect(epoch)
        have = self._keys.setdefault(epoch, {})
        if any(int(r) not in have for r in rows) and self._cache_read(epoch, rows):
            have = self._keys[epoch]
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
            self._cache_write(epoch)
        self._trim(epoch)
        return [have[int(r)] for r in rows]

    def prefetch(self, epoch: int, rows: Sequence[int]) -> bool:
        """Start `epoch`'s keys in the pool, asynchronously. False (and nothing started) when the
        keying would be serial: an in-process look-ahead would only move the cost, not hide it."""
        epoch = int(epoch)
        if epoch in self._pending or epoch in self._keys:
            return False
        rows = [int(r) for r in rows]
        if self._cache_read(epoch, rows):
            return False                            # already keyed, by an earlier process of this run
        w = self._workers_for(len(rows))
        if w <= 0:
            return False
        pool = self._get_pool(w)
        chunks = [(epoch, rows[i:i + CHUNK]) for i in range(0, len(rows), CHUNK)]
        self._pending[epoch] = (rows, pool.map_async(_child, chunks))
        return True
