"""Index tokens (D1; design §4): one example-local token per constant, drawn per LOAD.

An example's constants are every constant a hole of its target or of a shown slot names (its own
handle, its view, its companions), core constants aside. Per load, `draw_injection` gives each a
distinct handle in `[0, H)`, uniformly (a uniform sample of distinct handles, on the assembly's own
RNG stream, seeded by the load seed and the example). So an index carries no identity across examples
(NC-17): `η₅` is one constant here and another in the next example, or in this one's next epoch.

Overflow: when an example has more than `H` such constants, the ones left over are written `⟨c⟩`.
A SHOWN constant (a slot's) always gets a handle (NC-18): slots are at most `k_max ≤ H`, and they are
served first. After them come the constants the target mentions, then the rest, each class in a
seeded order, so an overflow takes the constants that are neither shown nor in the target first.

`H` follows D1's rule: the smallest power of two ≥ 400 with overflow in at most 0.1% of examples
(512 unless measured otherwise; `overflow_share` measures it on a built view).
"""
from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Collection, Sequence


@dataclass
class Injection:
    handle: dict[int, int]
    overflow: frozenset[int]


def draw_injection(shown: Sequence[int], in_target: Collection[int], others: Collection[int], H: int,
                   seed: int | str) -> Injection:
    """π for one load. `shown`: the slot constants, in slot order; `in_target`, `others`: the rest."""
    shown = [int(x) for x in shown]
    if len(set(shown)) != len(shown):
        raise ValueError("a constant occupies two slots")
    if len(shown) > H:
        raise ValueError(f"{len(shown)} shown constants against an index pool of {H}: every slot needs "
                         "its own handle (NC-18)")
    rng = random.Random(seed)
    s = set(shown)
    tgt = sorted({int(x) for x in in_target} - s)
    t = set(tgt)
    rest = sorted({int(x) for x in others} - s - t)
    rng.shuffle(tgt)
    rng.shuffle(rest)
    order = shown + tgt + rest
    n = min(H, len(order))
    handles = rng.sample(range(H), n)
    return Injection(dict(zip(order[:n], handles)), frozenset(order[n:]))


def power_of_two_rule(overflow_shares: dict[int, float], *, floor: int = 400, max_share: float = 0.001) -> int | None:
    """D1's rule over measured `{H: share of examples with any overflow}`: the smallest power of two
    `≥ floor` whose share is `≤ max_share`, or None when none measured qualifies."""
    for h in sorted(overflow_shares):
        if h >= floor and h & (h - 1) == 0 and overflow_shares[h] <= max_share:
            return h
    return None
