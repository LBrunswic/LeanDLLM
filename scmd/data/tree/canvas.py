"""The tree canvas: order ideals, the available frontier, π and its weights, and per-position features.

The contract between the data builder (`scmd.data.tree.assemble.collate_tree`, which calls
`draw_arrays` — `sample_state` + `features` + `score` — once per example and stacks the result),
the objective (`scmd.model.tree_objective`, which reads the batch they produce) and the sampler
(`scmd.model.tree_sample`, which grows a `PartialTree` and calls `available`, `features` and
`legal_mask`). The estimator these weights are exact for is `doc/tree-train/workload-2026-10-12.md`
§3 (D13, D14).

Pure Python plus numpy (imported inside the functions that build arrays), except `legal_mask` and
`legal_tables`, which import torch. `import scmd.data.tree.canvas` pulls in neither, so a dataloader
worker pays for neither until it builds a batch. No RNG is drawn from a global generator anywhere
here: every random choice takes an explicit `random.Random`, built by `state_rng` from
`scmd.common.rng.derive`, so `[S11]`'s bitwise resume holds — the state an example is trained on is
a pure function of `(seed, epoch, i)`, like every other per-example draw in
`scmd.data.view.assemble2` (`derive("v5e/…", seed, epoch, i)`, assemble2.py:255-372).

THE ORDER, AND THE ONE PLACE IT HAD TO BE DECIDED
─────────────────────────────────────────────────
`types.py` defines two relations: `parent[v] ≺ v`, and `after[v] = u` meaning the WHOLE subtree of
`u` precedes `v`. An `auto` node is revealed with its parent and is not a decision. The two collide
on an auto node that also carries `after` (a `ChildSpec(auto=c, chained=True)`): it cannot both be
revealed with its parent and wait for its predecessor. **Auto wins**: an auto node's `after` is
ignored by `available`, by `reveal` and by every π below, consistently, so the estimator stays exact
on whatever the grammar emits. Nothing in the five proposals produces such a node (chains are tactic
sequences and escape spans, neither determined), so this is a rule for a case that should not occur,
stated rather than left to whichever function met it first.

Under those relations the unrevealed decisions of any order ideal form a SERIES-PARALLEL poset:

    block(x) = x ; ( ∥_{r ∈ roots(x)} unit(r) )        x itself only while it is an unrevealed decision
    unit(r)  = block(r) ; ( ∥_{w ∈ akids(r)} unit(w) )

where `roots(x)` are x's children with no (effective) `after`, `akids(r)` the siblings chained
directly after `r`, `;` is series and `∥` parallel. Write `rem[x]` for the unrevealed decisions in
subtree(x) and `unit[x] = rem[x] + Σ_{akids} unit[w]`.

THE THREE POLICIES (π(v | S), v ∈ A(S))
───────────────────────────────────────
* `frontier`  — `1/|A(S)|`. Runnable by the sampler, so the loss it weights is a bound on the
                sampler's own likelihood (`frontier-random` in proposal-sampler-eval §1).
* `extension` — the UNIFORM LINEAR EXTENSION's first-element law. On the decomposition above a
                parallel split goes to each component in proportion to its WHOLE remaining size
                (`unit`, the series remainder included) and a series split goes to its first part
                only; the product telescopes to

                    π(v | S) = Π_{a ∈ v and its ancestors, a ≠ root}  unit[a] / rem[parent(a)]

                which is `h(v)/N` on a forest (`unit = rem`). Needs the gold remaining sizes, so it
                is TRAINING-only and refuses a grown tree. The tempting bug — sizing a component by
                its first part (`rem`) instead of `unit` — is a negative control in
                `tests/unit/test_tree_canvas.py`, checked against brute-force extension counting.
* `preorder`  — mass 1 on the leftmost available node in pre-order (the TreeAr control). Under it
                every state is a pre-order prefix, which is what lets `TreeArObjective` score all n
                decisions in one causal pass.

THE ESTIMATOR (`sample_state` + `weights`)
──────────────────────────────────────────
Draw m ~ U{0, …, n−1} (n = decisions) and run π from the empty state for m steps. Then for ANY
Markov π and any per-state loss ℓ,

    E_S[ Σ_{v∈A(S)} n·π(v|S)·ℓ_v(S) ] = E_{σ∼π}[ Σ_{i=1..n} ℓ_{σ_i}(σ_{<i}) ]

because step m+1 of the run picks v with probability π(v|S_m): scoring every available hole with
weight n·π is the Rao–Blackwellisation of "score the one node π picks next" (workload §3). The
weights over one state sum to n exactly, so a micro-batch's denominator is its decision count. Open
holes that are NOT available (a later tactic of an unfinished chain) are on the canvas with weight 0.
"""

from __future__ import annotations

import bisect
import random
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from scmd.common.rng import derive
from scmd.data.tree.types import (LEAF_CONST, LEAF_TOKEN, MAX_CHILD, MAX_DEPTH, PATH_LEN, POLICIES,
                                  TreeContractError, TreeExample, TreeLayout, TreeVocab)

#: The `target_id` of an unscored position (`F.cross_entropy`'s `ignore_index`, as everywhere in M3).
IGNORE_ID = -100


@dataclass
class PartialTree:
    """A tree being revealed: the same per-node arrays as `TreeExample`, plus a reveal flag.

    For TRAINING it is a gold `TreeExample` with `revealed` set by `sample_state`; every node exists
    and the unrevealed ones are hidden. For SAMPLING it is grown: a node exists once its parent's
    constructor is chosen (`TreeVocab.expand`), and `cons`/`leaf_kind`/`leaf_val` of an unrevealed
    node are -1/0/0. `leaf_val` of a revealed leaf is its MODEL id (token, core, `⟨self⟩` or pointer
    `V_out + j`), never a hole ordinal.

    `meta["gold"]` is True for a tree built by `from_example` (every node exists, so `extension`'s
    remaining sizes are known); a grown tree must not set it.
    """

    cons: list[int]
    leaf_kind: list[int]
    leaf_val: list[int]
    parent: list[int]
    child: list[int]
    slot: list[int]
    after: list[int]
    auto: list[bool]
    revealed: list[bool]
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def n_nodes(self) -> int:
        return len(self.cons)


# ══ structure ════════════════════════════════════════════════════════════════════════════════════
def _check_policy(policy: str) -> None:
    if policy not in POLICIES:
        raise TreeContractError(f"policy {policy!r} must be one of {POLICIES}")


def _eff_after(t: PartialTree, v: int) -> int:
    """`after[v]`, or -1 for an auto node (auto wins — module docstring)."""
    return -1 if t.auto[v] else t.after[v]


def _kids(t: PartialTree) -> list[list[int]]:
    """Children of every node, in `child` order. Requires `parent[v] < v` (pre-order on a gold tree,
    creation order on a grown one — a child is created after its parent's constructor is chosen)
    and `after[v] < v`."""
    n = t.n_nodes
    kids: list[list[int]] = [[] for _ in range(n)]
    for v in range(1, n):
        p = t.parent[v]
        if not 0 <= p < v:
            raise TreeContractError(f"node {v}'s parent {p} is not an earlier node")
        if t.after[v] >= v:
            raise TreeContractError(f"node {v}'s after {t.after[v]} is not an earlier node")
        kids[p].append(v)
    for ks in kids:
        if len(ks) > 1:
            ks.sort(key=lambda c: t.child[c])
    return kids


def _parent_open(t: PartialTree, v: int) -> bool:
    p = t.parent[v]
    return p < 0 or t.revealed[p]


def _sizes(t: PartialTree) -> tuple[list[int], list[int]]:
    """`(rem, unit)` from scratch: unrevealed decisions in subtree(x), and that plus the units chained
    after x. One reverse pass, valid because `parent[v] < v` and `after[v] < v`."""
    n = t.n_nodes
    rem = [0] * n
    unit = [0] * n
    for v in range(n - 1, -1, -1):
        if not t.revealed[v] and not t.auto[v]:
            rem[v] += 1
        unit[v] += rem[v]
        p = t.parent[v]
        if p >= 0:
            rem[p] += rem[v]
        u = _eff_after(t, v)
        if u >= 0:
            unit[u] += unit[v]
    return rem, unit


def _preorder(t: PartialTree, kids: list[list[int]] | None = None) -> list[int]:
    """Every existing node in pre-order (children by `child`). Equals `range(n)` on a gold tree."""
    kids = _kids(t) if kids is None else kids
    out: list[int] = []
    stack = [0]
    while stack:
        v = stack.pop()
        out.append(v)
        stack.extend(reversed(kids[v]))
    return out


# ══ the public state API ═════════════════════════════════════════════════════════════════════════
def from_example(ex: TreeExample, leaf_ids: Sequence[int]) -> PartialTree:
    """The gold tree with every node unrevealed; `leaf_ids[v]` is node v's model id (the assembler
    resolves hole ordinals per load), read at leaves only.

    The root is a decision (`types.TreeExample.validate` forbids an auto root), so the empty state
    has exactly one available hole — the root — and its auto-closure is revealed with it by `reveal`.
    """
    ex.validate()
    n = ex.n_nodes
    if len(leaf_ids) != n:
        raise TreeContractError(f"example {ex.i}: {len(leaf_ids)} leaf ids for {n} nodes")
    leaf_val = [int(leaf_ids[v]) if ex.cons[v] < 0 else 0 for v in range(n)]
    return PartialTree(cons=[int(c) for c in ex.cons], leaf_kind=[int(k) for k in ex.leaf_kind],
                       leaf_val=leaf_val, parent=[int(p) for p in ex.parent],
                       child=[int(c) for c in ex.child], slot=[int(s) for s in ex.slot],
                       after=[int(a) for a in ex.after], auto=[bool(a) for a in ex.auto],
                       revealed=[False] * n,
                       meta={"gold": True, "i": int(ex.i), "n_decisions": ex.n_decisions})


def _subtree_done(t: PartialTree, u: int, kids: list[list[int]]) -> bool:
    stack = [u]
    while stack:
        x = stack.pop()
        if not t.revealed[x]:
            return False
        stack.extend(kids[x])
    return True


def available(t: PartialTree) -> list[int]:
    """A(S): unrevealed nodes whose parent is revealed and whose `after` predecessor's whole
    subtree is revealed. Sorted ascending (pre-order for a gold tree)."""
    kids = _kids(t)
    rem, _ = _sizes(t)
    gold = bool(t.meta.get("gold"))
    out = []
    for v in range(t.n_nodes):
        if t.revealed[v] or not _parent_open(t, v):
            continue
        u = _eff_after(t, v)
        if u >= 0:
            # On a gold tree rem[u] == 0 IS "subtree(u) revealed" (its autos come with their
            # parents). A grown tree may hold an auto node the sampler has not revealed yet, which
            # rem does not count, so there the walk is the definition.
            if rem[u] > 0 or (not gold and not _subtree_done(t, u, kids)):
                continue
        out.append(v)
    return out


def open_holes(t: PartialTree) -> list[int]:
    """Unrevealed nodes whose parent is revealed (a superset of `available`): the canvas holes."""
    return [v for v in range(t.n_nodes) if not t.revealed[v] and _parent_open(t, v)]


def _auto_closure(t: PartialTree, v: int, kids: list[list[int]]) -> list[int]:
    out = []
    stack = [c for c in reversed(kids[v]) if t.auto[c]]
    while stack:
        x = stack.pop()
        out.append(x)
        stack.extend(c for c in reversed(kids[x]) if t.auto[c])
    return out


def reveal(t: PartialTree, v: int) -> None:
    """Reveal v and, transitively, every `auto` child of v (a determined constructor is revealed
    with its parent). Refuses a node that is not available — revealing outside A(S) would leave a
    state that is not an order ideal, and every weight computed on it would be meaningless."""
    if v not in available(t):
        raise TreeContractError(f"node {v} is not available (revealed={t.revealed[v]})")
    kids = _kids(t)
    t.revealed[v] = True
    for x in _auto_closure(t, v, kids):
        t.revealed[x] = True


def _ext_probs(t: PartialTree, avail: Sequence[int]) -> dict[int, float]:
    if not t.meta.get("gold"):
        raise TreeContractError(
            "policy 'extension' needs the gold tree's remaining subtree sizes, which a grown tree "
            "does not have (its unexpanded holes have no subtree yet); it is TRAINING-only — use "
            "'frontier' or 'preorder' to sample")
    rem, unit = _sizes(t)
    out = {}
    for v in avail:
        p = 1.0
        a = v
        while t.parent[a] >= 0:
            p *= unit[a] / rem[t.parent[a]]
            a = t.parent[a]
        out[v] = p
    return out


def _probs(t: PartialTree, policy: str) -> dict[int, float]:
    """π(· | S) over A(S), all at once."""
    _check_policy(policy)
    avail = available(t)
    if not avail:
        return {}
    if policy == "frontier":
        q = 1.0 / len(avail)
        return {v: q for v in avail}
    if policy == "preorder":
        rank = {x: r for r, x in enumerate(_preorder(t))}
        first = min(avail, key=rank.__getitem__)
        return {v: (1.0 if v == first else 0.0) for v in avail}
    return _ext_probs(t, avail)


def policy_prob(t: PartialTree, v: int, policy: str) -> float:
    """π(v | S) for v in `available(t)`; 0 otherwise. `policy` in `types.POLICIES`.

    `extension` needs the gold tree's remaining subtree sizes, so it is TRAINING-only; `frontier`
    and `preorder` are computable on a grown tree.
    """
    return _probs(t, policy).get(v, 0.0)


def weights(t: PartialTree, n: int, policy: str) -> dict[int, float]:
    """`{v: n · π(v | S)}` over `available(t)`. Sums to `n` (up to float rounding)."""
    return {v: n * p for v, p in _probs(t, policy).items()}


# ══ the state sampler ════════════════════════════════════════════════════════════════════════════
def state_rng(seed: int | str, epoch: int, i: int) -> random.Random:
    """THE stream an example's training state is drawn from: `derive("tree/state", seed, epoch, i)`.
    A pure function of its coordinates, like assemble2's `v5e/*` streams, so epoch 37 rebuilt alone
    draws the state it drew in the run and `num_workers` cannot move it."""
    return random.Random(derive("tree/state", seed, int(epoch), int(i)))


class _Engine:
    """Incremental `available` / `rem` / `unit` for running a policy on a GOLD tree.

    `sample_state` reveals up to n−1 decisions; recomputing `available` from scratch each step is
    O(n²) — ~2e5 node visits at the 440-node p99 (proposal-arch §1) per example per load, which a
    dataloader cannot afford. This keeps the three in O(depth · chain) per reveal. It is checked
    step by step against the from-scratch functions above (`test_engine_matches_scratch`), which
    remain the definition.
    """

    def __init__(self, t: PartialTree) -> None:
        self.t = t
        self.kids = _kids(t)
        n = t.n_nodes
        self.akids: list[list[int]] = [[] for _ in range(n)]
        for v in range(n):
            u = _eff_after(t, v)
            if u >= 0:
                self.akids[u].append(v)
        self.roots = [[c for c in ks if _eff_after(t, c) < 0] for ks in self.kids]
        self.rem, self.unit = _sizes(t)
        self.avail: list[int] = available(t)

    def _maybe_add(self, c: int) -> None:
        t = self.t
        if t.revealed[c] or t.auto[c] or not _parent_open(t, c):
            return
        u = _eff_after(t, c)
        if u >= 0 and self.rem[u] > 0:
            return
        i = bisect.bisect_left(self.avail, c)
        if i == len(self.avail) or self.avail[i] != c:
            self.avail.insert(i, c)

    def reveal(self, v: int) -> None:
        t = self.t
        i = bisect.bisect_left(self.avail, v)
        if i == len(self.avail) or self.avail[i] != v:
            raise TreeContractError(f"node {v} is not available")
        del self.avail[i]
        t.revealed[v] = True
        opened = [v]
        for x in _auto_closure(t, v, self.kids):
            t.revealed[x] = True
            opened.append(x)
        # v leaves every remaining count it was in: rem up the ancestors, unit up each ancestor's
        # chain of predecessors (an ancestor is in the unit of every node chained before it).
        finished = []
        a = v
        while a >= 0:
            self.rem[a] -= 1
            if self.rem[a] == 0:
                finished.append(a)
            y = a
            self.unit[y] -= 1
            while _eff_after(t, y) >= 0:
                y = t.after[y]
                self.unit[y] -= 1
            a = t.parent[a]
        for x in opened:
            for c in self.kids[x]:
                self._maybe_add(c)
        for a in finished:
            for w in self.akids[a]:
                self._maybe_add(w)

    def pick(self, policy: str, rng: random.Random) -> int:
        if policy == "frontier":
            return self.avail[rng.randrange(len(self.avail))]
        if policy == "preorder":
            return self.avail[0]  # a gold tree's index order IS its pre-order
        return self._pick_extension(rng)

    def _pick_extension(self, rng: random.Random) -> int:
        """Top-down descent of the series-parallel decomposition: a parallel split by `unit`, a
        series split to its first part. One `randrange` per parallel split with ≥ 2 live parts."""
        t = self.t
        x = 0
        while True:
            if not t.revealed[x]:
                return x  # block(x): x first, with probability 1
            r = self._choose([r for r in self.roots[x] if self.unit[r] > 0], rng)
            while self.rem[r] == 0:  # unit(r) with block(r) complete: its chained parts in parallel
                r = self._choose([w for w in self.akids[r] if self.unit[w] > 0], rng)
            x = r

    def _choose(self, parts: list[int], rng: random.Random) -> int:
        if len(parts) == 1:
            return parts[0]
        k = rng.randrange(sum(self.unit[r] for r in parts))
        for r in parts:
            k -= self.unit[r]
            if k < 0:
                return r
        raise AssertionError("unreachable")  # pragma: no cover


def sample_state(ex: TreeExample, leaf_ids: Sequence[int], policy: str,
                 rng: random.Random) -> tuple[PartialTree, int]:
    """Draw m ~ U{0, …, n−1} (n = decisions) and reveal m decisions by running π from the root.

    Returns the state and m. Under this law, scoring every v in `available` with weight
    `n · policy_prob(v)` is an exact Rao–Blackwellisation of the one-node any-order estimator.
    Draws from `rng` only (`state_rng` builds it): `randrange(n)` first, then per step one
    `randrange` for `frontier`, one per non-trivial parallel split for `extension`, none for
    `preorder`.
    """
    _check_policy(policy)
    t = from_example(ex, leaf_ids)
    n = ex.n_decisions
    m = rng.randrange(n)
    eng = _Engine(t)
    for _ in range(m):
        eng.reveal(eng.pick(policy, rng))
    return t, m


def reveal_all(ex: TreeExample, leaf_ids: Sequence[int]) -> PartialTree:
    """The gold tree fully revealed — TreeAr's canvas (every decision scored once, in pre-order)."""
    t = from_example(ex, leaf_ids)
    t.revealed = [True] * t.n_nodes
    return t


# ══ features ═════════════════════════════════════════════════════════════════════════════════════
def canvas_nodes(t: PartialTree) -> list[int]:
    """The canvas: revealed nodes and open holes, in pre-order of the (partial) tree. A node whose
    parent is unrevealed is not on it — its existence (a gold tree's) would leak the answer."""
    kids = _kids(t)
    out: list[int] = []
    stack = [0]
    while stack:
        v = stack.pop()
        out.append(v)
        if t.revealed[v]:
            stack.extend(reversed(kids[v]))
    return out


def features(t: PartialTree, layout: TreeLayout, *, k: int, ln: int, mask_id: int,
             pad_id: int = 0) -> dict[str, Any]:
    """The `TREE_BATCH_KEYS` arrays for ONE example (numpy, length `ln`), except `target_id` and
    `weight`, which the caller fills from the gold tree and `weights` (`score` does it); they are
    returned here as `IGNORE_ID` / 0.0 so the dict is complete.

    Canvas positions are the revealed nodes and the open holes, in pre-order of the (partial) tree.
    Returns also `"node_of_pos"` (the node index at each position, -1 for pad) so callers can map
    back. A hole carries `mask_id` and its STRUCTURE only (depth, child, parent kind, slot, path —
    all fixed by its revealed parent); nothing of its gold content reaches the arrays.

    `path[p, j]` is the branch taken at the (j+1)-th ancestor going up — `child[v] + 1` at j = 0,
    the parent's own `child + 1` at j = 1, … — clamped to `MAX_CHILD − 1` before the +1, 0 beyond
    the root (`shiv2019treepe`'s stack of branch choices, nearest first; proposal-graph §1).
    Pad positions: `pad_id`, mask False, 0 features, `parent_pos` and `node_of_pos` −1.
    Refuses a canvas longer than `ln` (D8: 0 rows over 1,024) rather than cutting it: a cut tree
    is a different tree.
    """
    import numpy as np
    nodes = canvas_nodes(t)
    if len(nodes) > ln:
        raise TreeContractError(f"canvas of {len(nodes)} positions exceeds ln = {ln}")
    n = t.n_nodes
    depth = [0] * n
    for v in range(1, n):
        depth[v] = depth[t.parent[v]] + 1
    pos_of = {v: p for p, v in enumerate(nodes)}
    out = {
        "canvas": np.full(ln, pad_id, dtype=np.int64),
        "canvas_mask": np.zeros(ln, dtype=bool),
        "depth": np.zeros(ln, dtype=np.int64),
        "child": np.zeros(ln, dtype=np.int64),
        "parent_cons": np.zeros(ln, dtype=np.int64),
        "slot": np.zeros(ln, dtype=np.int64),
        "path": np.zeros((ln, PATH_LEN), dtype=np.int64),
        "parent_pos": np.full(ln, -1, dtype=np.int64),
        "target_id": np.full(ln, IGNORE_ID, dtype=np.int64),
        "weight": np.zeros(ln, dtype=np.float32),
        "node_of_pos": np.full(ln, -1, dtype=np.int64),
    }
    for p, v in enumerate(nodes):
        if not t.revealed[v]:
            cid = mask_id
        elif t.cons[v] >= 0:
            cid = layout.cons_base + t.cons[v]
        else:
            cid = t.leaf_val[v]
        par = t.parent[v]
        out["canvas"][p] = cid
        out["canvas_mask"][p] = True
        out["depth"][p] = min(depth[v], MAX_DEPTH - 1)
        out["child"][p] = min(t.child[v], MAX_CHILD - 1) if par >= 0 else 0
        out["parent_cons"][p] = t.cons[par] + 1 if par >= 0 else 0
        out["slot"][p] = t.slot[v]
        out["parent_pos"][p] = pos_of[par] if par >= 0 else -1
        out["node_of_pos"][p] = v
        a, j = v, 0
        while t.parent[a] >= 0 and j < PATH_LEN:
            out["path"][p, j] = min(t.child[a], MAX_CHILD - 1) + 1
            a, j = t.parent[a], j + 1
    return out


def gold_output(t: PartialTree, v: int, layout: TreeLayout, k: int) -> int:
    """Node v's gold OUTPUT index: a leaf's model id (input id = output index on `[0, V_out + K)`),
    a constructor's `V_out + K + c`."""
    if t.cons[v] >= 0:
        return layout.cons_output(t.cons[v], k)
    g = t.leaf_val[v]
    if not 0 <= g < layout.v_out + k:
        raise TreeContractError(f"node {v}'s leaf id {g} is outside [0, V_out + K = "
                                f"{layout.v_out + k})")
    return g


def score(t: PartialTree, node_of_pos: Any, *, n: int, policy: str, layout: TreeLayout,
          k: int) -> tuple[Any, Any]:
    """`(target_id, weight)` for an MDLM state: every AVAILABLE hole with π > 0 gets its gold and
    `n·π(v|S)`; every other position (revealed, pad, open-but-unavailable) `IGNORE_ID` and 0."""
    import numpy as np
    ln = len(node_of_pos)
    tid = np.full(ln, IGNORE_ID, dtype=np.int64)
    w = np.zeros(ln, dtype=np.float32)
    wd = weights(t, n, policy)
    for p in range(ln):
        v = int(node_of_pos[p])
        if v >= 0 and wd.get(v, 0.0) > 0.0:
            tid[p] = gold_output(t, v, layout, k)
            w[p] = wd[v]
    return tid, w


def draw_arrays(ex: TreeExample, leaf_ids: Sequence[int], layout: TreeLayout, *, policy: str,
                rng: random.Random, k: int, ln: int, mask_id: int,
                pad_id: int = 0) -> dict[str, Any]:
    """One example's complete MDLM tree arrays: `sample_state` → `features` → `score`, plus
    `tree_n`, `tree_m`, `tree_t = (n − m)/n` (the masked fraction, for the loss-by-t buckets) and
    `tree_policy` (the index into `POLICIES`, so the objective can refuse a batch drawn under a
    different π than it was configured for — the forward ≠ weight negative control, as a check).
    `collate_tree` stacks these."""
    import numpy as np
    t, m = sample_state(ex, leaf_ids, policy, rng)
    n = ex.n_decisions
    out = features(t, layout, k=k, ln=ln, mask_id=mask_id, pad_id=pad_id)
    out["target_id"], out["weight"] = score(t, out["node_of_pos"], n=n, policy=policy,
                                            layout=layout, k=k)
    out["tree_n"] = np.int64(n)
    out["tree_m"] = np.int64(m)
    out["tree_t"] = np.float32((n - m) / n)
    out["tree_policy"] = np.int64(POLICIES.index(policy))
    return out


def ar_arrays(ex: TreeExample, leaf_ids: Sequence[int], layout: TreeLayout, *, k: int, ln: int,
              mask_id: int, pad_id: int = 0) -> dict[str, Any]:
    """One example's TreeAr arrays: the FULLY revealed canvas in pre-order, every decision scored
    once at weight 1 (auto nodes are on the canvas, unscored). `TreeArObjective` shifts the canvas
    right by one itself, as `ArObjective` builds `y_in`, so position v reads node v's structure and
    the content of everything before it — never its own."""
    import numpy as np
    t = reveal_all(ex, leaf_ids)
    out = features(t, layout, k=k, ln=ln, mask_id=mask_id, pad_id=pad_id)
    for p, v in enumerate(out["node_of_pos"].tolist()):
        if v >= 0 and not t.auto[v]:
            out["target_id"][p] = gold_output(t, v, layout, k)
            out["weight"][p] = 1.0
    out["tree_n"] = np.int64(ex.n_decisions)
    out["tree_m"] = np.int64(0)
    out["tree_t"] = np.float32(1.0)
    out["tree_policy"] = np.int64(POLICIES.index("preorder"))
    return out


# ══ legality (D10) ═══════════════════════════════════════════════════════════════════════════════
def legal_tables(vocab: TreeVocab, layout: TreeLayout, token_class: Sequence[bool],
                 const_class: Sequence[bool], device: Any = None,
                 leaf_cats: Any = None) -> dict[str, Any]:
    """The device tables `legal_mask` reads, from a `TreeVocab` and the two id-class vectors over
    `[0, V_out)`: which rows a TOKEN leaf may take (locals, field pieces, literals, words) and which
    a CONST leaf may (core rows and `⟨self⟩`; pointers are CONST-class by construction).

    `leaf_cats` (a `scmd.data.tree.leafcat.LeafCats`, optional) narrows a leaf PER SLOT to the ids the
    renderer writes there (`leaf_cat`, `cat_token`, `cat_const`): without it the tables are exactly
    D10's, bit for bit."""
    import torch
    if vocab.n_cons != layout.n_cons:
        raise TreeContractError(f"vocab has {vocab.n_cons} constructors, layout {layout.n_cons}")
    if len(token_class) != layout.v_out or len(const_class) != layout.v_out:
        raise TreeContractError(f"id-class vectors must have V_out = {layout.v_out} entries")
    import numpy as np

    # One scatter per table, not one torch `__setitem__` per entry: the element-wise loop took
    # 13.6 s for the built sidecar's 4,674 slots x 587 constructors [m] node1 2026-10-12 (cProfile of
    # `build_runner`), every run start. Same tables (`test_tree_canvas.py`).
    ac = np.zeros((vocab.n_slots, vocab.n_cons), dtype=bool)
    al = np.zeros((vocab.n_slots, 3), dtype=bool)
    for table, sets in ((ac, vocab.allowed_cons), (al, vocab.allowed_leaf)):
        rows = [s for s in range(vocab.n_slots) for _ in sets[s]]
        cols = [int(x) for s in range(vocab.n_slots) for x in sets[s]]
        table[rows, cols] = True
    out = {"allowed_cons": torch.from_numpy(ac).to(device),
           "allowed_leaf": torch.from_numpy(al).to(device),
           "token_class": torch.as_tensor(list(token_class), dtype=torch.bool, device=device),
           "const_class": torch.as_tensor(list(const_class), dtype=torch.bool, device=device)}
    if leaf_cats is not None:
        lt = leaf_cats.tables(int(layout.v_out))
        if len(lt["leaf_cat"]) != vocab.n_slots:
            raise TreeContractError(f"leaf categories cover {len(lt['leaf_cat'])} slots, the "
                                    f"vocabulary {vocab.n_slots}")
        out.update({k: torch.from_numpy(v).to(device) for k, v in lt.items()})
    return out


def legal_mask(slot: Any, vocab_tables: Mapping[str, Any], layout: TreeLayout, k: int) -> Any:
    """Bool `(…, V_out + K + n_cons)` from the slot ids `(…)` — `(B, Ln)` or an already-gathered
    `(N,)` (the objective gathers scored positions first: `(B, Ln, ~17k)` bools would be 0.5 GB at
    B = 32, Ln = 1,024 [d]) — and the device tables `vocab_tables` (`allowed_cons`
    `(n_slots, n_cons)`, `allowed_leaf` `(n_slots, 3)`, plus the id-class vectors `token_class` /
    `const_class` `(V_out,)` that say which of `[0, V_out)` are TOKEN-class and which are
    CONST-class (core rows and `⟨self⟩`)). Pointers `[V_out, V_out + K)` are CONST-class;
    constructors follow `allowed_cons`. Torch. A row in both classes is legal if either is."""
    import torch
    ac, al = vocab_tables["allowed_cons"], vocab_tables["allowed_leaf"]
    tok, con = vocab_tables["token_class"], vocab_tables["const_class"]
    if ac.shape[1] != layout.n_cons:
        raise TreeContractError(f"allowed_cons has {ac.shape[1]} columns, layout n_cons "
                                f"{layout.n_cons}")
    if tok.shape[0] != layout.v_out or con.shape[0] != layout.v_out:
        raise TreeContractError(f"id-class vectors must have V_out = {layout.v_out} entries")
    leaf_tok = al[slot, LEAF_TOKEN].unsqueeze(-1)
    leaf_con = al[slot, LEAF_CONST].unsqueeze(-1)
    if "leaf_cat" in vocab_tables:
        # per-slot leaf categories (`legal_tables(leaf_cats=…)`): a TOKEN leaf only among its
        # category's ids, a CONST leaf only where its category writes a constant
        cat = vocab_tables["leaf_cat"][slot]
        leaf_con = leaf_con & vocab_tables["cat_const"][cat].unsqueeze(-1)
        vocab_part = (leaf_tok & tok & vocab_tables["cat_token"][cat]) | (leaf_con & con)
    else:
        vocab_part = (leaf_tok & tok) | (leaf_con & con)
    ptr_part = leaf_con.expand(*leaf_con.shape[:-1], int(k))
    return torch.cat([vocab_part, ptr_part, ac[slot]], dim=-1)
