"""`cutoff_v1`: which rows an example shows besides BASE, so the target and the slots can be read
(design §2, "context"; draft Article 14(iii)).

THE POLICY (ancestor study E3b, `doc/v5e-ancestor-study-2026-10-04.md`): **SYM-total@64**. The target is
one more row. For every row `r` of `{target} ∪ BASE`, `D1(r)` is `r`'s kernel type references that are
neither instances nor projections, `r` itself excluded, ranked most specific first (fewest constants
whose type mentions it, then const id). The context deals them round-robin over `{target} ∪ BASE`, in
a per-load seeded order of those rows: each row in its turn adds the next row of its `D1` not yet
shown and not in `{target} ∪ BASE`, until `budget` rows are shown or every list is spent. A core
constant is never a slot, so it is never dealt. It is the only variant E3b measured that passes both
the 0.55 tell bound (within-example folded AUC 0.522 under the popularity-matched draw) and the
coverage rule (the target's D1 kept for 0.967 of print-family and 0.919 of term-family examples).

THE TARGET-FIRST ALTERNATIVE (`p5`, for ablation): the first `k` rows of a breadth-first walk over
kernel type references and definitions' equation lemmas from `{target} ∪ BASE`, the target's own D1
leading. E3 found it leaks gold at within-example AUC 0.88 at `k = 16`.

NC-20: a cutoff never sees the proof or the write-set. Both functions take BASE as an unordered set
and nothing else about the example; `tests/unit/test_view_cutoff.py` shows the output does not move
when the gold labels are permuted inside BASE or BASE is handed over in another order.
"""
from __future__ import annotations

import random
from typing import Callable, Collection, Iterable, Sequence


def d1_ranked(c: int, type_refs: Iterable[int], *, excluded: Callable[[int], bool],
              deg: Callable[[int], int]) -> list[int]:
    """`D1(c)`: its type references that `excluded` does not drop (instances, projections), `c`
    itself out, most specific first: ascending `deg` (how many constants' types mention it), then id."""
    return sorted({int(x) for x in type_refs if int(x) != c and not excluded(int(x))},
                  key=lambda x: (deg(x), x))


def sym_total(target: int, base: Collection[int], *, d1: Callable[[int], Sequence[int]],
              core: Collection[int] = frozenset(), budget: int = 64, seed: int | str = 0) -> list[int]:
    """SYM-total@`budget`: the context, in the order it was dealt."""
    rows = sorted({int(x) for x in base} | {int(target)})
    s0 = set(rows)
    core = frozenset(core)
    lists = {r: [x for x in d1(r) if x not in s0 and x not in core] for r in rows}
    order = list(rows)
    random.Random(seed).shuffle(order)
    shown: set[int] = set()
    ctx: list[int] = []
    ptr = dict.fromkeys(order, 0)
    while len(ctx) < budget:
        moved = False
        for r in order:
            L, j = lists[r], ptr[r]
            while j < len(L) and L[j] in shown:
                j += 1
            if j < len(L):
                shown.add(L[j])
                ctx.append(L[j])
                j += 1
                moved = True
            ptr[r] = j
            if len(ctx) == budget:
                break
        if not moved:
            break
    return ctx


def sym_each(target: int, base: Collection[int], *, d1: Callable[[int], Sequence[int]],
             core: Collection[int] = frozenset(), per_row: int = 2) -> list[int]:
    """SYM@`per_row`: the first `per_row` rows of every `D1(r)`, a row two lists share shown once."""
    rows = sorted({int(x) for x in base} | {int(target)})
    s0, core = set(rows), frozenset(core)
    out: list[int] = []
    seen: set[int] = set()
    for r in rows:
        for x in [y for y in d1(r) if y not in s0 and y not in core][:per_row]:
            if x not in seen:
                seen.add(x)
                out.append(x)
    return sorted(out)


def p5(target: int, base: Collection[int], *, type_refs: Callable[[int], Sequence[int]],
       equations: Callable[[int], Sequence[int]], excluded: Callable[[int], bool],
       core: Collection[int] = frozenset(), k: int = 16,
       fill: Callable[[set[int], int], list[int]] | None = None) -> list[int]:
    """P5@`k` (E3's target-first reference): the first `k` rows of the breadth-first order over type
    references and equation lemmas from `{target} ∪ BASE`, the target's D1 leading the first layer;
    `fill(shown, limit)` (E3's instance fill) tops a short walk up."""
    b = sorted({int(x) for x in base} - {int(target)})
    s0 = [int(target)] + b
    core = frozenset(core)
    shown = set(s0) | set(core)
    tr = {int(x) for x in type_refs(target)}
    out: list[int] = []
    frontier, first = s0, True
    while frontier and len(out) < k:
        n_t, n_e = [], []
        for x in frontier:
            for y in type_refs(x):
                y = int(y)
                if y not in shown:
                    shown.add(y)
                    n_t.append(y)
        for x in frontier:
            for y in equations(x):
                y = int(y)
                if y not in shown:
                    shown.add(y)
                    n_e.append(y)
        if first:
            lead = [y for y in n_t if y in tr and not excluded(y)]
            n_t = lead + [y for y in n_t if not (y in tr and not excluded(y))]
            first = False
        layer = n_t + n_e
        out += layer
        frontier = layer
    out = out[:k]
    if len(out) < k and fill is not None:
        out += [x for x in fill(set(s0) | set(out), k - len(out)) if x not in core][:k - len(out)]
    return out
