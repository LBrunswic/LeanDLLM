"""Seed derivation. The reason "resume at epoch 37 and get the same distractors" is true.

THE INVARIANT
─────────────
`ScmdDataset.__getitem__` must be a pure function of `(run_seed, epoch, example_id)` — never of
worker id, iteration order, or wall-clock. Whitepaper §7.2 rests the entire data-ceiling argument
on per-epoch distractor resampling ("the theorem repeats but the instance does not"), and §9's
ablations compare runs that must have seen identical inputs. Both collapse if the epoch's
composition cannot be reproduced.

Two consequences that are easy to get wrong:

  * Epoch 37 built ALONE must equal epoch 37 built after epochs 0..36. So the stream is derived
    from the epoch *number*, never advanced by iterating previous epochs. A resumed run therefore
    needs no replay, and a single ablation epoch can be rebuilt in isolation for inspection.
  * Two dataloader workers must not collide or overlap. Deriving per-example rather than
    per-worker makes worker count irrelevant to the data — so changing `num_workers` for
    throughput cannot change the science.

WHY BLAKE2B AND NOT `numpy.random.SeedSequence.spawn`
─────────────────────────────────────────────────────
`SeedSequence` is excellent, but its spawn-key semantics are a numpy implementation detail, and we
run numpy 2.4.2 on node1 against a laptop that will drift. A digest of a canonical byte string is
version-independent, host-independent, and reproducible from a written record — which is what a
provenance chain needs. This module is stdlib-only for the same reason; the numpy `Generator`
helper imports numpy inside the function so `scmd.common` stays importable on a bare interpreter.
"""

from __future__ import annotations

import hashlib
from typing import Any, Final

#: Domain separator, so a seed derived for distractors can never equal one derived for masking even
#: if every other coordinate matches. Bumping this reseeds the world; it is a breaking change.
_DOMAIN: Final[bytes] = b"scmd/rng/v1"

#: numpy Generators want a 64-bit seed; python's `random` accepts arbitrary ints.
_MASK64: Final[int] = (1 << 64) - 1


def derive(*parts: Any) -> int:
    """A 64-bit seed from an ordered tuple of coordinates.

    Coordinates are stringified and NUL-joined, so `derive(1, 23)` and `derive(12, 3)` differ —
    the failure mode of naive concatenation. Order matters and is part of the identity.

        >>> derive("run7", 37, 1024) == derive("run7", 37, 1024)
        True
    """
    h = hashlib.blake2b(_DOMAIN, digest_size=8)
    for p in parts:
        h.update(b"\0")
        h.update(str(p).encode("utf-8"))
    return int.from_bytes(h.digest(), "big") & _MASK64


def example_seed(run_seed: int | str, epoch: int, example_id: int) -> int:
    """The seed for one training instance. THE reproducibility primitive.

    Independent of worker id and of every other epoch, which is what makes epoch 37 rebuildable on
    its own and makes `num_workers` a pure throughput knob.
    """
    return derive("example", run_seed, int(epoch), int(example_id))


def epoch_seed(run_seed: int | str, epoch: int) -> int:
    """The seed for epoch-level decisions: the shuffle order and the curriculum draw.

    Stored in every checkpoint's `meta.json`. Without it a resume re-draws a *different* epoch
    composition, and the loss curve would then describe a trajectory that never happened.
    """
    return derive("epoch", run_seed, int(epoch))


def stream_seed(run_seed: int | str, name: str) -> int:
    """A named side-stream — model init, dropout, sampling — kept off the data streams.

    Separation matters: changing the number of denoising steps at eval must not perturb the data
    order, or two "identical" runs would diverge for a reason nobody would look for.
    """
    return derive("stream", run_seed, name)


def python_random(seed: int):
    """A `random.Random` — isolated, never the global instance.

    The global `random` module is shared with every library in the process; a dependency that draws
    from it would silently shift our stream. Only a local instance is reproducible.
    """
    import random
    return random.Random(seed)


def numpy_generator(seed: int):
    """A `numpy.random.Generator` (PCG64) from a derived seed.

    numpy is imported here rather than at module scope so `scmd.common.rng` stays usable on an
    interpreter without numpy — `scmd.lean` needs seed derivation for deterministic fixture
    selection and must not drag numpy in to get it.
    """
    import numpy as np
    return np.random.Generator(np.random.PCG64(seed))
