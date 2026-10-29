"""The code-tree training contract (X-065…): one gold proof as a tree, and the batch the tree model reads.

This module is the INTERFACE every tree component is written against: the sidecar builder
(`scmd.data.tree.build`), the assembler (`scmd.data.tree.assemble`), the objective
(`scmd.model.tree_objective`), the model's tree mode (`Scmd.decode_tree`), the sampler
(`scmd.model.tree_sample`) and the renderer (`scmd.lean.tree_print`). It has no heavy imports, so
`import scmd` keeps working on a bare interpreter. The design is `doc/tree-train/workload-2026-10-12.md`.

THE OBJECT
──────────
A proof is the Lean surface `Syntax` of the text after the declaration's value separator, as the
X-064 oracle stored it (`/data/scmd/data/x064/full-v2/…`, printer v2). The model's tree:

* drops the wrappers Lean restores itself or a table re-inflates (grouping `paren` except a cdot
  scope, `hygieneInfo`, empty `optConfig`, empty `null`) — `scmd.data.tree.canon`;
* never emits an atom its slot determines: such atoms are re-inflated at print time;
* stores the remaining nodes in PRE-ORDER. Node 0 is the root.

Every node is one of:

* a CONSTRUCTOR node: `cons >= 0`, an index into `TreeVocab.kinds` (node kinds, `null/k` list-length
  buckets, the choice atoms, `⟨other/L⟩`, `⟨dotted/k⟩`). Its children are the next nodes whose
  `parent` is it, in `child` order.
* a LEAF: `cons == -1`, with `leaf_kind` saying how `leaf_val` is read:
    - `LEAF_TOKEN`: `leaf_val` is a cst2k id in `[0, V)` — a canonical local (`x₀…h₆₃`, `this`), a
      field name piece, a literal character, a syntax word, or one token of an escape span;
    - `LEAF_CONST`: a global constant. `leaf_val` is the HOLE ORDINAL `h` — the index into the view
      example's `proof_holes`, i.e. the h-th `HOLE_ID` of its flat proof stream. Resolution to
      `⟨self⟩` / a core id / a pointer `V_out + j` is the view assembler's, per load, unchanged
      (`scmd.data.view.assemble2.V5eAssembler.assemble`), so both paths see one injection.

THE ORDER (what may be revealed before what)
────────────────────────────────────────────
`parent[v] ≺ v` always. Additionally `after[v] = u >= 0` means the WHOLE subtree of `u` precedes
`v` (the tactic chain `subtree(t_i) ≺ t_{i+1}`, and left-to-right order inside an escape span).
`auto[v]` marks a node revealed atomically with its parent (a determined constructor): it is never
a decision and is not counted in `n`. Under these two relations the masked region of any order
ideal is a series-parallel poset, which is what makes `scmd.model.tree_objective`'s frontier
weights exact.

THE BATCH (`collate_tree` → `Scmd.decode_tree`)
───────────────────────────────────────────────
Encoder keys are exactly `collate_v5e`'s (`target`, `target_mask`, `premise`, `premise_len`,
`premise_mask`, `slot_handle`, `premise_role`, …). Tree keys, all `(B, Ln)` unless noted:

* `canvas`      int64 — the INPUT id at each canvas position: a revealed leaf's model id (`[0, V_out)`
                token/core, `V_out + j` pointer, `self_id` for `⟨self⟩`), a revealed constructor as
                `cons_base + c` (`TreeLayout.cons_base`), or `MASK_ID` at an open hole; `PAD` beyond.
* `canvas_mask` bool  — real positions.
* `depth`       int64 — tree depth (root 0), clamped to `MAX_DEPTH - 1`.
* `child`       int64 — child index under the parent, clamped to `MAX_CHILD - 1`.
* `parent_cons` int64 — the parent's constructor id + 1 (0 for the root).
* `slot`        int64 — the slot id (`TreeVocab.slot_keys`), the legality key of the position.
* `path`        int64 `(B, Ln, PATH_LEN)` — the child indices of the last `PATH_LEN` ancestors, + 1,
                0-padded (Shiv & Quirk-style tree positional code).
* `parent_pos`  int64 — canvas position of the parent (-1 for the root), for an ancestor bias.
* `target_id`   int64 — the gold OUTPUT index at a scored hole: `[0, V_out)` token/core,
                `V_out + j` pointer, `V_out + K + c` constructor (K = this batch's pointer width); -100
                elsewhere.
* `weight`      float32 — the hole's estimator weight `n · π(v | S)` (0 where not scored).
* `legal`       bool `(B, Ln, V_out + K + n_cons)` is NOT shipped (`legal_mask`: 0.5 GB at B = 32,
                Ln = 1,024 [d]) and the MODEL never applies it: `Scmd.decode_tree` returns raw
                logits. Legality (D10) is `scmd.data.tree.canvas.legal_mask`'s, built from
                `canvas.legal_tables` and the `slot` key, and applied by the objective
                (`TreeMdlmObjective` / `TreeArObjective`, on the gathered scored rows only) and by
                the sampler.

Output index space at a tree position: `[0, V_out)` vocabulary · `[V_out, V_out + K)` pointers ·
`[V_out + K, V_out + K + n_cons)` constructors.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Final, Mapping, Sequence

FORMAT: Final[str] = "scmd-tree/1"

#: leaf kinds (`cons == -1` nodes)
LEAF_NONE: Final[int] = 0      # a constructor node
LEAF_TOKEN: Final[int] = 1     # cst2k id in [0, V)
LEAF_CONST: Final[int] = 2     # hole ordinal into the view example's proof_holes

#: structural-encoding caps
MAX_DEPTH: Final[int] = 64
MAX_CHILD: Final[int] = 80
PATH_LEN: Final[int] = 16

#: the estimator's frontier policies (`scmd.model.tree_objective`); `frontier` is the default
POLICIES: Final[tuple[str, ...]] = ("frontier", "extension", "preorder")


class TreeContractError(ValueError):
    """A tree example or batch that breaks this module's contract."""


@dataclass(frozen=True)
class TreeExample:
    """One gold proof tree in pre-order. All sequences have length `n_nodes`."""

    #: view example index (row of `examples/` in the scmd-view/2 shard) and its const id
    i: int
    const_id: int
    cons: Sequence[int]        # constructor id, or -1 for a leaf
    leaf_kind: Sequence[int]   # LEAF_NONE / LEAF_TOKEN / LEAF_CONST
    leaf_val: Sequence[int]    # cst2k id (TOKEN) or hole ordinal (CONST); 0 for constructors
    parent: Sequence[int]      # pre-order index of the parent, -1 for the root
    child: Sequence[int]       # index among the parent's children
    slot: Sequence[int]        # slot id (legality key)
    after: Sequence[int]       # whole-subtree predecessor, -1 if none
    auto: Sequence[bool]       # revealed with its parent; not a decision

    @property
    def n_nodes(self) -> int:
        return len(self.cons)

    @property
    def n_decisions(self) -> int:
        return sum(1 for a in self.auto if not a)

    def validate(self) -> None:
        n = self.n_nodes
        for name in ("leaf_kind", "leaf_val", "parent", "child", "slot", "after", "auto"):
            if len(getattr(self, name)) != n:
                raise TreeContractError(f"example {self.i}: {name} has {len(getattr(self, name))} "
                                        f"entries for {n} nodes")
        if n == 0:
            raise TreeContractError(f"example {self.i}: empty tree")
        if self.parent[0] != -1:
            raise TreeContractError(f"example {self.i}: node 0 is not the root")
        if self.auto[0]:
            raise TreeContractError(f"example {self.i}: the root cannot be auto-filled")
        for v in range(1, n):
            p = self.parent[v]
            if not 0 <= p < v:
                raise TreeContractError(f"example {self.i}: node {v}'s parent {p} is not earlier "
                                        "in pre-order")
            if self.cons[p] < 0:
                raise TreeContractError(f"example {self.i}: node {v}'s parent {p} is a leaf")
            u = self.after[v]
            if u != -1 and not (0 <= u < v and self.parent[u] == p):
                raise TreeContractError(f"example {self.i}: node {v}'s `after` {u} is not an "
                                        "earlier sibling")
        for v in range(n):
            leaf = self.cons[v] < 0
            if leaf != (self.leaf_kind[v] != LEAF_NONE):
                raise TreeContractError(f"example {self.i}: node {v} cons/leaf_kind disagree")
            if self.auto[v] and leaf:
                raise TreeContractError(f"example {self.i}: leaf {v} marked auto")


@dataclass(frozen=True)
class ChildSpec:
    """One child position a constructor opens when it is chosen (`TreeVocab.expand`)."""

    #: the slot id of the new position (its legality key)
    slot: int
    #: a determined constructor auto-filled at this position (revealed with its parent, not a
    #: decision), or -1 when the model must choose
    auto: int = -1
    #: True when this child may be revealed only after the PREVIOUS child's whole subtree is
    #: complete (the tactic chain; left-to-right escape spans). Becomes `TreeExample.after`.
    chained: bool = False


@dataclass(frozen=True)
class TreeVocab:
    """The constructor alphabet and the per-slot legality table (`scmd.data.tree.vocab`)."""

    #: constructor names; the index is the constructor id `c`
    kinds: tuple[str, ...]
    #: slot keys; the index is the slot id. A key is `"<anchor kind>#<child index>"` (list indices
    #: folded) as `tools/measure/tree_census.py` defines a slot.
    slot_keys: tuple[str, ...]
    #: per slot id: the allowed constructor ids, and whether each leaf kind is allowed there
    allowed_cons: tuple[frozenset[int], ...]
    allowed_leaf: tuple[frozenset[int], ...]
    #: the grammar the sampler expands with, as `scmd.data.tree.vocab` builds it: whatever tables
    #: `expand` needs (arity per constructor, child slot ids, list/element slot maps, chained
    #: children, determined constructors per slot). Opaque to every other module.
    grammar: Mapping[str, Any] = field(default_factory=dict)
    #: free-form provenance (tree source sha, coverage, K, bucket edges, …)
    meta: Mapping[str, Any] = field(default_factory=dict)

    def expand(self, c: int, slot: int) -> tuple[ChildSpec, ...]:
        """The child positions constructor `c` opens when chosen at a position of slot id `slot`.

        THE GRAMMAR CONTRACT: for every gold tree, expanding each constructor node with this
        function reproduces exactly that node's children (their slots, auto fills and chaining) —
        `scmd.data.tree.build` asserts it on every row it writes, `tests/unit/test_tree_data.py` on
        the fixture and `tests/unit/test_tree_sidecar_measure.py` over the built sidecar. Implemented in
        `scmd.data.tree.vocab.expand`.
        """
        from scmd.data.tree.vocab import expand
        return expand(self, int(c), int(slot))

    @property
    def n_cons(self) -> int:
        return len(self.kinds)

    @property
    def n_slots(self) -> int:
        return len(self.slot_keys)

    def sha(self) -> str:
        import hashlib
        import json
        doc = {"kinds": list(self.kinds), "slot_keys": list(self.slot_keys),
               "allowed_cons": [sorted(s) for s in self.allowed_cons],
               "allowed_leaf": [sorted(s) for s in self.allowed_leaf]}
        return hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":"))
                              .encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class TreeLayout:
    """The v5e `IdLayout` plus the constructor block. `IdLayout` itself is untouched.

    INPUT ids: constructors embed at `[cons_base, cons_base + n_cons)`, after `⟨c⟩`.
    OUTPUT indices: `[V_out + K, V_out + K + n_cons)`, K being the batch's pointer width.
    """

    vocab_size: int
    n_core: int
    k_max: int
    H: int
    n_cons: int

    @property
    def v_out(self) -> int:
        return self.vocab_size + self.n_core

    @property
    def index_base(self) -> int:
        return self.v_out + self.k_max

    @property
    def overflow_id(self) -> int:
        return self.index_base + self.H

    @property
    def cons_base(self) -> int:
        return self.overflow_id + 1

    @property
    def n_input_ids(self) -> int:
        return self.cons_base + self.n_cons

    def cons_output(self, c: int, k: int) -> int:
        return self.v_out + int(k) + int(c)


TREE_BATCH_KEYS: Final[tuple[str, ...]] = ("canvas", "canvas_mask", "depth", "child", "parent_cons",
                                           "slot", "path", "parent_pos", "target_id", "weight")
