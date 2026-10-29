"""`TreeAssembler`: one load of a tree example — the view assembler's load, unchanged, plus the gold tree
and each leaf's MODEL id (D4, view §1.3) — and `collate_tree`, the batch the tree model reads.

`scmd.data.view.assemble2.V5eAssembler` is wrapped, never modified: it draws the distractors, the slot
order and the injection π for `(i, seed, epoch)` and fills the flat proof's holes. The tree's global
leaves are HOLE ORDINALS (the h-th `HOLE_ID` of the view's flat proof), so each one's model id is read
off that same injected proof — `⟨self⟩`, a core token or the pointer `V_out + j` — and both paths see
one injection. A LEAF_TOKEN's id is its stored cst2k id. This module draws nothing from any RNG of its
own: an `assemble` returns the view assembler's `AssembledV5e` bit for bit (`tests/unit/test_tree_data.py`).

`collate_tree` stacks, per example, the encoder keys exactly as `collate_v5e` builds them and the
canvas arrays `scmd.data.tree.canvas.draw_arrays` (or `ar_arrays`) draws, with the training state
drawn from `canvas.state_rng(seed, epoch, i)` — a pure function of the load's coordinates, so
`[S11]`'s bitwise resume is a property of the data path alone (`scmd.model.tree_objective`'s
module docstring).
"""
from __future__ import annotations

from collections import Counter
from typing import Any, Sequence

from scmd.data.tree.shard import SidecarMismatch, TreeShard
from scmd.data.tree.types import (LEAF_CONST, LEAF_TOKEN, POLICIES, TreeContractError, TreeExample,
                                  TreeLayout)

HOLE_ID = -1


class TreeAssembler:
    """`strict` (default): a LEAF_CONST whose hole the view's load did not RESOLVE raises.

    WHAT "UNRESOLVED" LOOKS LIKE IN THE VIEW'S OUTPUT. `V5eAssembler.assemble` never leaves a proof
    hole as `HOLE_ID`: a proof constant that is in no slot, not core and not the target is counted
    `write_set_missing` and — under its `strict=False` — written as `overflow_id` (`⟨c⟩`); the
    `deps_removed` evaluation control writes `overflow_id` too (`gold_removed_in_proof`,
    assemble2.py `assemble`). So the guard reads `overflow_id`, the value the view actually writes,
    and `HOLE_ID` as well (a hole no fill reached, which only a broken assembler could produce).
    Stage 1's guard compared against `HOLE_ID` alone and so could never fire on a real load (review
    of tt/data; the stage-2 fix). `⟨c⟩` is not a model OUTPUT id — a leaf carrying it would be a gold
    the head cannot write, and `canvas.gold_output` would refuse it only if the hole were scored.

    `strict=False` keeps the id and counts it in `unresolved`; `collate_tree` refuses such a leaf
    whatever this says, so a non-strict assembler is for measurement, never for a batch."""

    def __init__(self, view_asm: Any, tree: TreeShard, *, strict: bool = True):
        import numpy as np
        self.view = view_asm
        self.tree = tree
        self.strict = strict
        self.unresolved = 0
        #: the view's `⟨c⟩` id, which it writes at a proof hole it could not resolve
        self.overflow_id = int(view_asm.overflow_id)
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
                if x == self.overflow_id or x == HOLE_ID:
                    if self.strict:
                        why = ("unfilled" if x == HOLE_ID else
                               "⟨c⟩: write_set_missing or gold_removed_in_proof")
                        raise ValueError(f"example {i}: hole ordinal {h} is unresolved in the "
                                         f"view's load ({why})")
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


# ══ the batch ════════════════════════════════════════════════════════════════════════════════════
#: The per-example scalars `draw_arrays` / `ar_arrays` add to `TREE_BATCH_KEYS`.
TREE_EXTRA_KEYS: tuple[str, ...] = ("tree_n", "tree_m", "tree_t", "tree_policy")
#: The smallest canvas bucket, as `V5eSource._bucket`'s proof axis starts at 16.
LN_MIN = 16


def ln_bucket(n: int, cap: int, lo: int = LN_MIN) -> int:
    """The power-of-two canvas length that holds `n` positions, at least `lo`, at most `cap` (D8:
    1,024; 0 rows over). Refuses `n > cap` rather than cutting: a cut tree is a different tree."""
    if n > cap:
        raise TreeContractError(f"a canvas of {n} positions exceeds the cap ln = {cap}")
    w = lo
    while w < n:
        w *= 2
    return min(w, cap)


def check_leaf_ids(ex: TreeExample, ids: Sequence[int], layout: TreeLayout, *, n_real: int,
                   i: int) -> None:
    """Refuse any leaf whose model id is not a gold the tree head can write at its kind: a
    LEAF_TOKEN in `[0, V)`; a LEAF_CONST in `[0, V_out)` (⟨self⟩ or a core row) or a pointer
    `[V_out, V_out + n_real)` to a REAL slot of this example. `⟨c⟩`, an index id, `HOLE_ID` or a
    pointer past the example's slots is an unresolved global leaf, and a batch never carries one."""
    v_tok, v_out = layout.vocab_size, layout.v_out
    for v in range(ex.n_nodes):
        k, x = ex.leaf_kind[v], int(ids[v])
        if k == LEAF_TOKEN and not 0 <= x < v_tok:
            raise TreeContractError(f"example {i}: token leaf {v} has id {x} outside [0, V = {v_tok})")
        if k == LEAF_CONST and not 0 <= x < v_out + n_real:
            raise TreeContractError(
                f"example {i}: global leaf {v} (hole ordinal {ex.leaf_val[v]}) resolved to {x}, "
                f"outside [0, V_out + real slots = {v_out + n_real}) — an unresolved leaf "
                f"(⟨c⟩ = {layout.overflow_id}) refused, never trained on")


def collate_tree(loads: Sequence[tuple[Any, TreeExample, Sequence[int]]], *, layout: TreeLayout,
                 policy: str, seed: int | str, epoch: int, lt: int, ly: int, lp: int,
                 k: int | None = None, ln_cap: int = 1024, mask_id: int | None = None,
                 ar: bool = False, check_layout: Any = None,
                 stats: Counter | None = None) -> dict[str, Any]:
    """`TreeAssembler.assemble` loads -> one batch: `collate_v5e`'s keys (the encoder half,
    unchanged, at the model's `lt`/`ly`/`lp` and pointer width `k`) plus `TREE_BATCH_KEYS` and
    `TREE_EXTRA_KEYS`, stacked, numpy.

    * `K` is the collated premise axis (`k`, or the batch's largest bucket), and every
      constructor's `target_id` is `V_out + K + c` at THAT `K` (`canvas.gold_output`).
    * Each example's state is drawn from `canvas.state_rng(seed, epoch, i)`, `i` its VIEW row, by
      running `policy` (D14); `ar=True` builds the TreeAr canvas instead (`canvas.ar_arrays`: the
      full gold tree in pre-order, every decision at weight 1, `tree_policy = preorder`).
    * The canvas axis is the batch's power-of-two bucket of its longest canvas, `>= LN_MIN` and
      `<= ln_cap` (D8). Only padding is dropped.
    * Every leaf id is checked (`check_leaf_ids`) BEFORE a state is drawn: an unresolved global leaf
      is refused, never masked.

    `stats` (a Counter) collects `tree_canvas_ln<L>` per batch and the decision / scored counts.
    """
    import numpy as np

    from scmd.common.schemas import MASK_ID
    from scmd.data.tree import canvas as CV
    from scmd.data.view.assemble2 import collate_v5e

    if policy not in POLICIES:
        raise TreeContractError(f"policy {policy!r} must be one of {POLICIES}")
    if ar and policy != "preorder":
        raise TreeContractError("the TreeAr canvas is the preorder one; ar=True needs policy "
                                f"'preorder', got {policy!r}")
    if not ar and policy == "preorder":
        raise TreeContractError("policy 'preorder' is the TreeAr control (ar=True), never an MDLM "
                                "state (TreeMdlmObjective refuses it; proposal-arch §1)")
    if not loads:
        raise TreeContractError("an empty tree batch")
    mask_id = MASK_ID if mask_id is None else int(mask_id)
    out = collate_v5e([a for a, _ex, _ids in loads], lt=lt, ly=ly, lp=lp, k=k, layout=check_layout)
    kk = int(out["premise"].shape[1])
    if kk > layout.k_max:
        raise TreeContractError(f"the batch's pointer width {kk} exceeds k_max {layout.k_max}")
    rows = []
    for b, (a, ex, ids) in enumerate(loads):
        if int(a.i) != int(ex.i):
            raise TreeContractError(f"batch row {b}: the view load is row {a.i}, the tree row {ex.i}")
        n_real = int(out["premise_mask"][b].sum())
        check_leaf_ids(ex, ids, layout, n_real=n_real, i=int(a.i))
        if ar:
            rows.append(CV.ar_arrays(ex, ids, layout, k=kk, ln=ln_cap, mask_id=mask_id))
        else:
            rows.append(CV.draw_arrays(ex, ids, layout, policy=policy,
                                       rng=CV.state_rng(seed, int(epoch), int(a.i)), k=kk,
                                       ln=ln_cap, mask_id=mask_id))
    ln = ln_bucket(max(int(r["canvas_mask"].sum()) for r in rows), ln_cap)
    for key in ("canvas", "canvas_mask", "depth", "child", "parent_cons", "slot", "path",
                "parent_pos", "target_id", "weight", "node_of_pos"):
        out[key] = np.stack([r[key][:ln] for r in rows])
    for key in TREE_EXTRA_KEYS:
        out[key] = np.stack([np.asarray(r[key]) for r in rows])
    if stats is not None:
        stats[f"tree_canvas_ln{ln}"] += 1
        stats["tree_decisions"] += int(out["tree_n"].sum())
        stats["tree_scored"] += int((out["weight"] > 0).sum())
    return out


__all__ = ["HOLE_ID", "LN_MIN", "TREE_EXTRA_KEYS", "TreeAssembler", "check_leaf_ids",
           "collate_tree", "ln_bucket"]
