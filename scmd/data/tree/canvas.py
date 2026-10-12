"""The tree canvas: order ideals, the available frontier, π and its weights, and per-position features.

INTERFACE STUB (C0). The signatures below are the contract between the data builder
(`scmd.data.tree.assemble.collate_tree`, which calls `sample_state` and `features`), the objective
(`scmd.model.tree_objective`, which reads the batch they produce) and the sampler
(`scmd.model.tree_sample`, which grows a `PartialTree` and calls `available`, `features` and
`legal_mask`). The objective builder owns the implementation. See
`doc/tree-train/workload-2026-10-12.md` §3 for the estimator these weights are exact for.

Pure Python plus numpy, except `legal_mask`, which is torch. No RNG is drawn from a global
generator anywhere here: every random choice takes an explicit `random.Random` built from
`scmd.common.rng.derive(...)`, so `[S11]`'s bitwise resume holds.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from scmd.data.tree.types import TreeExample, TreeLayout, TreeVocab


@dataclass
class PartialTree:
    """A tree being revealed: the same per-node arrays as `TreeExample`, plus a reveal flag.

    For TRAINING it is a gold `TreeExample` with `revealed` set by `sample_state`; every node exists
    and the unrevealed ones are hidden. For SAMPLING it is grown: a node exists once its parent's
    constructor is chosen (`TreeVocab.expand`), and `cons`/`leaf_kind`/`leaf_val` of an unrevealed
    node are -1/0/0. `leaf_val` of a revealed leaf is its MODEL id (token, core, `⟨self⟩` or pointer
    `V_out + j`), never a hole ordinal.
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


def from_example(ex: TreeExample, leaf_ids: Sequence[int]) -> PartialTree:
    """The gold tree with every node unrevealed except the root's auto-closure; `leaf_ids[v]` is
    node v's model id (the assembler resolves hole ordinals per load)."""
    raise NotImplementedError


def available(t: PartialTree) -> list[int]:
    """A(S): unrevealed nodes whose parent is revealed and whose `after` predecessor's whole
    subtree is revealed. Sorted ascending (pre-order for a gold tree)."""
    raise NotImplementedError


def open_holes(t: PartialTree) -> list[int]:
    """Unrevealed nodes whose parent is revealed (a superset of `available`): the canvas holes."""
    raise NotImplementedError


def reveal(t: PartialTree, v: int) -> None:
    """Reveal v and, transitively, every `auto` child of v (a determined constructor is revealed
    with its parent)."""
    raise NotImplementedError


def policy_prob(t: PartialTree, v: int, policy: str) -> float:
    """π(v | S) for v in `available(t)`; 0 otherwise. `policy` in `types.POLICIES`.

    `extension` needs the gold tree's remaining subtree sizes, so it is TRAINING-only; `frontier`
    and `preorder` are computable on a grown tree.
    """
    raise NotImplementedError


def sample_state(ex: TreeExample, leaf_ids: Sequence[int], policy: str,
                 rng: random.Random) -> tuple[PartialTree, int]:
    """Draw m ~ U{0, …, n−1} (n = decisions) and reveal m decisions by running π from the root.

    Returns the state and m. Under this law, scoring every v in `available` with weight
    `n · policy_prob(v)` is an exact Rao–Blackwellisation of the one-node any-order estimator.
    """
    raise NotImplementedError


def weights(t: PartialTree, n: int, policy: str) -> dict[int, float]:
    """`{v: n · π(v | S)}` over `available(t)`."""
    raise NotImplementedError


def features(t: PartialTree, layout: TreeLayout, *, k: int, ln: int, mask_id: int,
             pad_id: int = 0) -> dict[str, Any]:
    """The `TREE_BATCH_KEYS` arrays for ONE example (numpy, length `ln`), except `target_id` and
    `weight`, which the caller fills from the gold tree and `weights`.

    Canvas positions are the revealed nodes and the open holes, in pre-order of the (partial) tree.
    Returns also `"node_of_pos"` (the node index at each position, -1 for pad) so callers can map
    back.
    """
    raise NotImplementedError


def legal_mask(slot: Any, vocab_tables: Mapping[str, Any], layout: TreeLayout, k: int) -> Any:
    """Bool `(B, Ln, V_out + K + n_cons)` from the slot ids `(B, Ln)` and the device tables
    `vocab_tables` (`allowed_cons` `(n_slots, n_cons)`, `allowed_leaf` `(n_slots, 3)`, plus the
    id-class vectors that say which of `[0, V_out)` are TOKEN-class and which are CONST-class
    (core rows and `⟨self⟩`)). Pointers `[V_out, V_out + K)` are CONST-class; constructors follow
    `allowed_cons`. Torch."""
    raise NotImplementedError
