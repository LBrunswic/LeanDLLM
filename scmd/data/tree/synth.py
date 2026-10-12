"""Small synthetic `TreeExample`s for the tree components' unit tests — never for training.

Every tree component (canvas, objective, sampler) needs gold trees that exercise the ORDER, not the
grammar: constructor and leaf nodes, tactic-style chains (`after`), a branching chain (two siblings
`after` the same one — still series-parallel), and `auto` nodes, some of them carrying `after`
(the case `canvas`'s "auto wins" rule decides). These are drawn here from an explicit
`random.Random`, so a test names its trees by seed, and the real sidecar
(`scmd.data.tree.build`) is never a dependency of a `unit`-tier test.

The id world is `LAYOUT` (V = 10 tokens, 2 core rows, pointer width `K`, 5 constructors) with four
slots: 0 constructor-only, 1 TOKEN leaf, 2 CONST leaf, 3 anything. `leaf_ids` are MODEL ids:
TOKEN leaves in `[0, 10)`, CONST leaves on a core row `[10, 12)` or a pointer `[12, 12 + K)`.
"""

from __future__ import annotations

import random
from typing import Any

from scmd.data.tree.types import (LEAF_CONST, LEAF_NONE, LEAF_TOKEN, TreeExample, TreeLayout,
                                  TreeVocab)

LAYOUT = TreeLayout(vocab_size=10, n_core=2, k_max=4, H=4, n_cons=5)
#: the batch pointer width the synthetic leaves use
K = 3
SLOT_NODE, SLOT_TOKEN, SLOT_CONST, SLOT_ANY = 0, 1, 2, 3
VOCAB = TreeVocab(
    kinds=tuple(f"k{c}" for c in range(LAYOUT.n_cons)),
    slot_keys=("node#0", "tok#0", "const#0", "any#0"),
    allowed_cons=(frozenset(range(5)), frozenset(), frozenset(), frozenset(range(5))),
    allowed_leaf=(frozenset(), frozenset({LEAF_TOKEN}), frozenset({LEAF_CONST}),
                  frozenset({LEAF_TOKEN, LEAF_CONST})),
)
TOKEN_CLASS = tuple([True] * LAYOUT.vocab_size + [False] * LAYOUT.n_core)
CONST_CLASS = tuple([False] * LAYOUT.vocab_size + [True] * LAYOUT.n_core)


def build(spec: Any, *, i: int = 0) -> tuple[TreeExample, list[int]]:
    """A `TreeExample` and its `leaf_ids` from a nested spec, numbered in pre-order.

    A spec node is a dict: `{"cons": c, "kids": [...], "auto": bool, "after": j, "slot": s}` for a
    constructor, `{"leaf": model_id, "after": j, "slot": s}` for a leaf; `after` is the index of an
    EARLIER sibling in the parent's `kids` list (or absent).
    """
    rows: list[dict[str, Any]] = []

    def walk(node: dict[str, Any], parent: int, child: int, sib_index: list[int]) -> int:
        v = len(rows)
        leaf = "leaf" in node
        lid = int(node["leaf"]) if leaf else 0
        kind = LEAF_NONE if not leaf else (LEAF_TOKEN if lid < LAYOUT.vocab_size else LEAF_CONST)
        slot = node.get("slot", SLOT_NODE if not leaf else
                        (SLOT_TOKEN if kind == LEAF_TOKEN else SLOT_CONST))
        a = node.get("after")
        rows.append({"cons": -1 if leaf else int(node["cons"]), "leaf_kind": kind,
                     "leaf_id": lid, "parent": parent, "child": child, "slot": slot,
                     "after": -1 if a is None else sib_index[a], "auto": bool(node.get("auto"))})
        mine: list[int] = []
        for j, kid in enumerate(node.get("kids", ())):
            mine.append(walk(kid, v, j, mine))
        return v

    walk(spec, -1, 0, [])
    ex = TreeExample(i=i, const_id=0, cons=[r["cons"] for r in rows],
                     leaf_kind=[r["leaf_kind"] for r in rows], leaf_val=[0] * len(rows),
                     parent=[r["parent"] for r in rows], child=[r["child"] for r in rows],
                     slot=[r["slot"] for r in rows], after=[r["after"] for r in rows],
                     auto=[r["auto"] for r in rows])
    ex.validate()
    return ex, [r["leaf_id"] for r in rows]


def random_spec(rng: random.Random, *, max_decisions: int = 9, max_nodes: int = 14,
                p_leaf: float = 0.45, p_auto: float = 0.2, p_chain: float = 0.55,
                p_branch: float = 0.15, p_auto_after: float = 0.3) -> dict[str, Any]:
    """A random nested spec with between 1 and `max_decisions` decisions."""
    root: dict[str, Any] = {"cons": rng.randrange(LAYOUT.n_cons), "kids": [],
                            "slot": rng.choice((SLOT_NODE, SLOT_ANY))}
    cons_nodes = [root]
    target = rng.randint(1, max_decisions)
    n_dec, n_nodes = 1, 1
    while n_dec < target and n_nodes < max_nodes:
        par = rng.choice(cons_nodes)
        if rng.random() < p_leaf:
            lid = rng.randrange(LAYOUT.v_out + K)
            node: dict[str, Any] = {"leaf": lid}
            if rng.random() < 0.3:
                node["slot"] = SLOT_ANY
            n_dec += 1
        else:
            auto = rng.random() < p_auto
            node = {"cons": rng.randrange(LAYOUT.n_cons), "kids": [], "auto": auto,
                    "slot": rng.choice((SLOT_NODE, SLOT_ANY))}
            cons_nodes.append(node)
            n_dec += 0 if auto else 1
        par["kids"].append(node)
        n_nodes += 1
    for par in cons_nodes:
        kids = par["kids"]
        for j in range(1, len(kids)):
            if kids[j].get("auto") and rng.random() >= p_auto_after:
                continue
            r = rng.random()
            if r < p_chain:
                kids[j]["after"] = j - 1
            elif r < p_chain + p_branch:
                kids[j]["after"] = rng.randrange(j)
    return root


def random_tree(seed: int, **kw: Any) -> tuple[TreeExample, list[int]]:
    return build(random_spec(random.Random(seed), **kw), i=seed)


def designed_series_parallel() -> tuple[TreeExample, list[int]]:
    """The smallest tree on which the series bug, frontier ≠ extension and uniform weights all
    differ: root r with a chain `A ; B` (A a constructor with one leaf child) parallel to a leaf C.
    After r, the true extension law gives A 3/4 (unit {A, a1, B}) and C 1/4; the series bug gives
    A 2/3 (it sizes A's component by A's subtree alone)."""
    return build({"cons": 0, "kids": [
        {"cons": 1, "kids": [{"leaf": 2}]},
        {"leaf": 3, "after": 0},
        {"leaf": 4},
    ]})


def designed_tactic_block() -> tuple[TreeExample, list[int]]:
    """A tactic-block-shaped tree: a three-step chain whose middle step has a term subtree and an
    auto-filled determined node, beside a parallel focus block of two leaves."""
    return build({"cons": 0, "kids": [
        {"cons": 1, "kids": [{"leaf": 1}, {"leaf": 11}]},
        {"cons": 2, "after": 0, "kids": [{"cons": 3, "auto": True, "kids": [{"leaf": 12}]},
                                          {"leaf": 5}]},
        {"leaf": 6, "after": 1},
        {"cons": 4, "kids": [{"leaf": 7}, {"leaf": 13, "after": 0}]},
    ]})
