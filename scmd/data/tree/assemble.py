"""`TreeAssembler`: one load of a tree example — the view assembler's load, unchanged, plus the gold tree
and each leaf's MODEL id (D4, view §1.3).

`scmd.data.view.assemble2.V5eAssembler` is wrapped, never modified: it draws the distractors, the slot
order and the injection π for `(i, seed, epoch)` and fills the flat proof's holes. The tree's global
leaves are HOLE ORDINALS (the h-th `HOLE_ID` of the view's flat proof), so each one's model id is read
off that same injected proof — `⟨self⟩`, a core token or the pointer `V_out + j` — and both paths see
one injection. A LEAF_TOKEN's id is its stored cst2k id. This module draws nothing from any RNG of its
own: an `assemble` returns the view assembler's `AssembledV5e` bit for bit (`tests/unit/test_tree_data.py`).

`collate_tree` (the canvas batch) is the integration's: it needs `scmd.data.tree.canvas`.
"""
from __future__ import annotations

from typing import Any

from scmd.data.tree.shard import SidecarMismatch, TreeShard
from scmd.data.tree.types import LEAF_CONST, LEAF_TOKEN, TreeExample

HOLE_ID = -1


class TreeAssembler:
    """`strict` (default): a LEAF_CONST whose hole the view left unfilled (`V5eAssembler(strict=False)`
    keeps a `write_set_missing` hole as `HOLE_ID` = -1, which is also the constructor sentinel) raises.
    `strict=False` keeps the -1 and counts it in `unresolved`; a collate must refuse or mask it."""

    def __init__(self, view_asm: Any, tree: TreeShard, *, strict: bool = True):
        import numpy as np
        self.view = view_asm
        self.tree = tree
        self.strict = strict
        self.unresolved = 0
        s = view_asm.s
        if len(s.const) != len(tree.const) or not np.array_equal(np.asarray(s.const), tree.const):
            raise SidecarMismatch("the sidecar's const ids are not the view assembler's shard's")

    def leaf_ids(self, ex: TreeExample, proof: Any, i: int) -> list[int]:
        """Each node's model id: `proof` (the injected flat proof) at the hole positions for a
        LEAF_CONST, the stored id for a LEAF_TOKEN, -1 at a constructor."""
        s = self.view.s
        raw = s.ex("proof", i)
        pos = [j for j, x in enumerate(raw.tolist()) if x == HOLE_ID]
        out = []
        for v in range(ex.n_nodes):
            k = ex.leaf_kind[v]
            if k == LEAF_CONST:
                h = ex.leaf_val[v]
                if not 0 <= h < len(pos):
                    raise ValueError(f"example {i}: hole ordinal {h} of {len(pos)}")
                x = int(proof[pos[h]])
                if x == HOLE_ID:
                    if self.strict:
                        raise ValueError(f"example {i}: hole ordinal {h} is unfilled in the view's load")
                    self.unresolved += 1
                out.append(x)
            elif k == LEAF_TOKEN:
                out.append(int(ex.leaf_val[v]))
            else:
                out.append(-1)
        return out

    def assemble(self, i: int, *, seed: int | str = 0, epoch: int = 0, draw: str | None = None,
                 plan: Any = None):
        """`(AssembledV5e, TreeExample, leaf_ids)` for one load."""
        a = self.view.assemble(i, seed=seed, epoch=epoch, draw=draw, plan=plan)
        ex = self.tree.example(i)
        return a, ex, self.leaf_ids(ex, a.proof, i)
