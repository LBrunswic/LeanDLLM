"""`TreeSampler`: grow a proof TREE from the root, a frontier policy at a time (workload §2 row
"sampler", D13, D19; `doc/tree-train/proposal-sampler-eval.md` §1).

THE STATE
─────────
Each batch row grows a `scmd.data.tree.canvas.PartialTree` from one root hole. A node exists once its
parent's constructor is chosen: choosing `c` at a position of slot `s` opens `TreeVocab.expand(c, s)`
(`ChildSpec(slot, auto, chained)`), numbered `child = 0, 1, …` and with `after` = the previous
sibling for a chained child — exactly `scmd.data.tree.build.flatten_example`'s numbering
(build.py:201-217), so a grown tree and a gold tree have the same arrays for the same choices. An
`auto` child is a determined constructor: it is created REVEALED, with its own children, and is never
a decision (D11). `leaf_val` of a revealed leaf is the MODEL id the head emitted (a cst2k token, a
core row, `⟨self⟩` or the pointer `V_out + j`), never a hole ordinal — names are resolved after the
draw, by the renderer (D20).

ONE STEP (all live rows at once)
────────────────────────────────
1. `canvas.features` per row — the SAME function the training collate calls — stacked to the live
   rows' longest canvas, then `Scmd.decode_tree` on the encoding computed ONCE per call. Under the
   `preorder` policy the canvas is shifted right by one with `bos_id` first, by
   `TreeArObjective.shifted` itself, so a causal TreeAr model reads at its next hole exactly what it
   read in training (`scmd.model.tree_objective`, "THE TWO ARMS"): every node before the hole in
   pre-order is revealed and present, and causality hides everything after it.
2. At the positions the policy draws at, the logits are masked by three terms, ANDed:
   * D10's legality, `canvas.legal_mask` with `canvas.legal_tables` — the training objective's mask;
   * the example's REAL pointer slots (`premise_mask`): a pointer to a padded slot names nothing;
   * the BUDGET (proposal-sampler-eval §1): a choice is legal only if the tree can still be
     completed within `ln` canvas positions. `min_sizes` computes, once per vocabulary, the least
     number of nodes that completes a hole of each slot (`hole_min`) and that a constructor opens at
     a slot, itself included (`cons_min`) — a static fixed point over the grammar. A row carries
     `LB = n_nodes + Σ_{open holes h} (hole_min[h] − 1)`, a lower bound on its final size, and a
     choice of cost `x` at hole `v` is legal iff `LB − hole_min[v] + x ≤ ln`. The argmin choice at
     every hole keeps `LB` where it was, so while `LB ≤ ln` (true at the root, `hole_min[root] ≤
     ln`) some choice is always legal and the canvas NEVER overflows.
3. A draw is an inverse-CDF categorical over the tempered masked distribution, from a COUNTER-BASED
   uniform `u = H(seed, draw index, step, node)` (D19; splitmix64, Python integers, so exact on every
   host). A row's draw is a function of its own seed, its own draw index and its own history, and of
   nothing about the batch it sits in — batch size, the other rows, compaction. That is what makes
   dropping finished rows from the decoder exact with no replay (contrast `ConfidenceSampler`'s
   `burned_steps`, sample.py). The LOGITS are only as batch-independent as the kernels are, so a
   comparison stays within one card (GAP-M7-008; proposal-sampler-eval §1).
4. The policy picks which holes to commit, and commits them ONE AT A TIME in rank order (confidence,
   then canvas position), re-checking the budget after each — two holes of one step interact only
   through it — and re-drawing, with the same `u`, a draw an earlier commit of the step made
   illegal (`redrawn`, `ViewGrammar.settle`'s rule, sample.py).

THE POLICIES (`POLICIES`)
─────────────────────────
* `frontier-random` — one available hole, uniform over A(S) (`H(…, node=-1, salt=1)` picks it):
                      the one sampler whose law the `frontier` training loss bounds exactly (D14).
* `sequential`      — one hole: the most confident of the draws at every available hole.
* `confidence-topq` — the `ceil(|A| / steps_left)` most confident, `steps_left = max_steps − step + 1`.
* `parallel`        — every available hole.
* `preorder`        — the leftmost available hole in pre-order, shifted canvas (above). Requires a
                      causal model; every other policy requires a bidirectional one (`require_arm`).
`confidence` is the UNTEMPERED probability of the drawn id under the masked distribution, as
`ConfidenceSampler` ranks.

WHAT THE RENDERER CAN WRITE (render-safe mode: `leaf_cats`, and `grammar` per call)
──────────────────────────────────────────────────────────────────────────────────
D10 admits every TOKEN-class cst2k id at any slot that admits a TOKEN leaf, and the renderer
(`scmd.data.tree.render`) cannot write most of them: the CPU micro smoke (20261012T230113Z) had 42 of
its 64 `ok` trees refused by `render.to_plain` — a template at a leaf ("template N is short of a
filler") or, inside an escape, a template followed by a non-name ("id N fills a hole but is not a
name"). Built with `leaf_cats` (`scmd.data.tree.leafcat.leaf_categories`) the sampler:
* narrows every leaf to its slot's CATEGORY (`canvas.legal_tables(leaf_cats=…)`): numeral
  characters under `⟨num/k⟩`, identifier pieces under `⟨dotted/k⟩`, the slot's atoms at a syntax-word
  slot, locals / identifier-shaped words / the slot's atoms / constants at a name-like slot;
* drops core rows that name no constant (`id_classes(core=…)`), which `NameResolver` refuses;
* constrains every ESCAPE NODE (`⟨other/L⟩`, L chained leaves of `⟨other⟩#0`; `⟨other/more⟩`'s 32 and
  not its continuation) by `scmd.model.syntax.ViewGrammar` — the flat l1 hole grammar, the SAME code,
  not a copy — over the node's leaves in order: committed leaves as they are, open ones masked, the
  node's last leaf the stream's end (`b_L = 0`), so every template is followed by its names inside the
  node and the node ends with 0 open holes. A name is always legal there (the grammar's invariant), so
  the escape adds no `illegal` state. `grammar` is the example's `view_grammar` (its real pointers,
  the arm's core), passed per `sample` call; a render-safe sampler refuses a call without it;
* computes the budget with the leaves the categories leave (`min_sizes(leaf_ok=…)`): 62 atom slots of
  the built sidecar hold only scoped-notation atoms no base symbol spells, so no leaf stands there.
A tree every hole of which was drawn under these masks renders (`tests/unit/test_tree_render_safe.py`,
`tests/unit/test_tree_render_safe_measure.py`). Without `leaf_cats` the sampler is the stage-2 one,
bit for bit.

D27 — TRAINING READS THE SAME TABLES. `render_safe_tables(vocab, layout, tok, core=…)` builds the
render-safe `TreeLegality` (tables, id classes, leaf categories); `scmd.eval.v5e_cli.tree_sampler`
hands it to `TreeSampler(legality=…)` and `scmd.train.tree.TreeSource` builds its objective's tables
from the same call, so the loss is normalised over exactly the ids the sampler may draw (D14: the
`frontier` loss bounds the sampler's law only when both read one mask). The escape grammar stays a
sampling-time constraint: it is per example and not a static table.

TERMINATION, AND THE TWO COUNTERS THAT MUST BE ZERO
───────────────────────────────────────────────────
A row is `ok` when it has no open hole. At `max_steps` (default `ln`: every one-per-step policy
finishes a tree of ≤ `ln` decisions in ≤ `ln` steps) a row with holes left is `step_cap` — a FAILED
draw, recorded with its holes open; nothing is force-filled. `illegal` (a hole whose masked
distribution is empty) and `canvas_overflow` (a row past `ln` nodes) are BUGS: the budget term makes
both impossible, so they are counted, never handled, and `tests/unit/test_tree_sample.py` asserts 0.

THE RESULT (`TreeSampled`)
──────────────────────────
`.y` — `(B, ln)` int64: each row's final canvas in pre-order, the training canvas's ids
(`canvas.features`): a constructor at `cons_base + c`, a leaf at its model id, `MASK_ID` at a hole a
`step_cap` row left open, `PAD_ID` beyond the tree. `.trees` — per row
`{"tree": {cons, leaf_kind, leaf_val, parent, child, slot, after, auto}, "status", "n_nodes",
"n_steps"}`, the arrays renumbered to pre-order (node 0 the root, a parent before its children —
`types.TreeExample`'s convention); an open hole is `cons = -1, leaf_kind = LEAF_NONE`.

M3: never imports `scmd.lean`. Imports torch; numpy only through `canvas.features`.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Final, Mapping, Sequence

import torch
from torch import Tensor

from scmd.common.schemas import MASK_ID, PAD_ID, PROOF_ID
from scmd.data.tree import canvas as _canvas
from scmd.data.tree.types import (LEAF_CONST, LEAF_NONE, LEAF_TOKEN, TreeContractError, TreeLayout,
                                  TreeVocab)
from scmd.model.objective import require_arm

#: the sampler's frontier policies (proposal-sampler-eval §1's table, in its order)
POLICIES: Final[tuple[str, ...]] = ("frontier-random", "sequential", "confidence-topq", "parallel",
                                    "preorder")
DEFAULT_POLICY: Final[str] = "frontier-random"
#: a draw's outcome. `canvas_overflow` and `illegal` are bug states the budget and legality masks
#: make unreachable; they exist so that a bug is a recorded status, never a silent truncation.
STATUSES: Final[tuple[str, ...]] = ("ok", "step_cap", "canvas_overflow", "illegal")
#: `DRAW_TEMPERATURE` on the flat path (scmd/eval/v5e_draw.py), the proposal's "same as flat".
DEFAULT_TEMPERATURE: Final[float] = 0.7
#: `⟨self⟩`'s cst2k id and the count of specials (ids 0–7: pad, mask, the four section markers,
#: eos, unk), the stage-2 id-class ruling: `⟨self⟩` and the core rows are CONST-class, `[9, V)`
#: TOKEN-class, the specials neither. The CLI passes the view tokenizer's own `self_id`.
SELF_ID: Final[int] = 8
N_SPECIAL: Final[int] = 8
#: a completion cost no finite tree reaches (`min_sizes`); far above any `ln`, far below int64.
INF: Final[int] = 1 << 40

_M64 = (1 << 64) - 1


class TreeSampleError(ValueError):
    """A sampler configuration or call this module refuses."""


# ══ the counter-based RNG (D19) ═══════════════════════════════════════════════════════════════════
def _mix(x: int) -> int:
    """splitmix64's finaliser (Steele, Lea & Flood 2014), on Python ints masked to 64 bits."""
    x = (x + 0x9E3779B97F4A7C15) & _M64
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & _M64
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & _M64
    return x ^ (x >> 31)


def counter_uniform(seed: int, draw: int, step: int, node: int, salt: int = 0) -> float:
    """`u ∈ [0, 1)` as a pure function of `(seed, draw, step, node, salt)` — D19's
    `H(target_seed(draw_seed, key), draw_index, step, node)`. 53 bits, one double's mantissa."""
    h = _mix(int(seed) & _M64)
    for v in (draw, step, node, salt):
        h = _mix(h ^ (int(v) & _M64))
    return (h >> 11) * (1.0 / (1 << 53))


def inverse_cdf(p: Tensor, u: float) -> int:
    """The index an inverse-CDF draw at `u` takes from the (unnormalised, non-negative) weights `p`
    (1-D, float64): the first `i` with `cdf[i] > u · cdf[-1]`. The cdf only rises at `p > 0`, so the
    index always has `p > 0`; `u · total` rounding up to `total` takes the last positive entry."""
    cdf = torch.cumsum(p, 0)
    total = float(cdf[-1])
    if not total > 0.0 or not math.isfinite(total):
        raise TreeSampleError("inverse_cdf over an empty or non-finite distribution")
    i = int(torch.searchsorted(cdf, torch.tensor([u * total], dtype=cdf.dtype), right=True)[0])
    if i >= p.shape[0]:
        i = int((p > 0).nonzero()[-1])
    return i


# ══ the id classes and the budget tables ═══════════════════════════════════════════════════════════
def id_classes(layout: TreeLayout, *, self_id: int = SELF_ID, n_special: int = N_SPECIAL,
               core: Sequence[Any] | None = None) -> tuple[list[bool], list[bool]]:
    """`(token_class, const_class)` over `[0, V_out)` for `canvas.legal_tables` (stage-2 ruling):
    `[n_special, V)` minus `⟨self⟩` TOKEN-class; `⟨self⟩` and the core rows `[V, V_out)` CONST-class;
    the specials neither. Pointers are CONST-class in `canvas.legal_mask` itself.

    `core` (the arm's core list, `core[j]` the constant of row `V + j` or None), when given, drops
    from CONST-class the core rows that name NO constant: `render.NameResolver` refuses them ("core
    token … names no constant of this view"), exactly as the flat l1 grammar marks them BAD
    (`scmd.eval.v5e_draw.view_grammar`). Without it the classes are the stage-2 ruling's, unchanged."""
    V, v_out = int(layout.vocab_size), int(layout.v_out)
    if not n_special <= self_id < V:
        raise TreeSampleError(f"self_id {self_id} is not a cst2k row in [{n_special}, {V})")
    tok = [n_special <= x < V and x != self_id for x in range(v_out)]
    if core is None:
        con = [x == self_id or x >= V for x in range(v_out)]
    else:
        named = [j < len(core) and core[j] is not None for j in range(v_out - V)]
        con = [x == self_id or (x >= V and named[x - V]) for x in range(v_out)]
    return tok, con


@dataclass(frozen=True, eq=False)
class TreeLegality:
    """The legality a tree is trained AND grown under (D27): `tables` (`canvas.legal_tables`'s
    device tables — `legal_mask` reads them), the id classes they were built from, and the leaf
    categories that narrowed them (None: D10's wide tables, the stage-2 ruling bit for bit).

    `TreeSampler` and `scmd.train.tree.TreeSource` both take theirs from `tree_legality` /
    `render_safe_tables`, so the mask the loss is normalised under and the mask the sampler draws
    under are one object built by one function, never two that happen to agree."""

    tables: dict[str, Any]
    token_class: tuple[bool, ...]
    const_class: tuple[bool, ...]
    leaf_cats: Any
    self_id: int
    core_named_only: bool

    @property
    def render_safe(self) -> bool:
        return self.leaf_cats is not None

    def summary(self) -> dict[str, Any]:
        """What a manifest or `describe()` records: the id-class sizes and, render-safe, the leaf
        categories' summary (`LeafCats.summary`)."""
        out: dict[str, Any] = {"render_safe": self.render_safe,
                               "core_named_only": self.core_named_only, "self_id": self.self_id,
                               "id_classes": {"token": int(sum(self.token_class)),
                                              "const": int(sum(self.const_class))}}
        if self.leaf_cats is not None:
            out["leaf_cats"] = self.leaf_cats.summary()
        return out


def tree_legality(vocab: TreeVocab, layout: TreeLayout, *, self_id: int = SELF_ID,
                  n_special: int = N_SPECIAL, core: Sequence[Any] | None = None,
                  leaf_cats: Any = None, device: Any = None) -> TreeLegality:
    """`id_classes(layout, self_id, n_special, core)` then `canvas.legal_tables(…, leaf_cats)` on
    `device` — the ONE construction of the legality tables (D27). Without `core` and `leaf_cats` it
    is D10's mask exactly (the stage-2 ruling)."""
    tok, con = id_classes(layout, self_id=int(self_id), n_special=int(n_special), core=core)
    tables = _canvas.legal_tables(vocab, layout, tok, con, device=device, leaf_cats=leaf_cats)
    return TreeLegality(tables=tables, token_class=tuple(tok), const_class=tuple(con),
                        leaf_cats=leaf_cats, self_id=int(self_id), core_named_only=core is not None)


def render_safe_tables(vocab: TreeVocab, layout: TreeLayout, tok: Any, *, core: Sequence[Any],
                       n_special: int = N_SPECIAL, device: Any = None) -> TreeLegality:
    """The RENDER-SAFE legality (module docstring, "WHAT THE RENDERER CAN WRITE") from the view
    tokenizer `tok` and the arm's core list: `leaf_categories(vocab, tok)`, `⟨self⟩` = `tok.self_id`,
    core rows naming no constant dropped. D27: training (`TreeSource.legality`) and sampling
    (`scmd.eval.v5e_cli.tree_sampler`) both call this, so they share one mask. The escape grammar
    is not a table — it is per example and applied by the sampler (`sample(grammar=…)`)."""
    from scmd.data.tree.leafcat import leaf_categories

    if core is None:
        raise TreeSampleError("render_safe_tables needs the arm's core list (core rows naming no "
                              "constant are not render-safe)")
    return tree_legality(vocab, layout, self_id=int(tok.self_id), n_special=n_special,
                         core=list(core), leaf_cats=leaf_categories(vocab, tok), device=device)


@dataclass(frozen=True)
class MinSizes:
    """`hole_min[s]`: least nodes completing an open hole of slot `s` (1 when a leaf is legal there);
    `cons_min[s, c]`: least nodes in the subtree constructor `c` opens at slot `s`, itself included
    (`INF` when `c` is not legal at `s`, or no finite completion exists). Both int64."""

    hole_min: Tensor
    cons_min: Tensor
    n_rounds: int


_MIN_CACHE: dict[tuple[int, Any], tuple[TreeVocab, MinSizes]] = {}


def min_sizes(vocab: TreeVocab, leaf_ok: Sequence[bool] | None = None) -> MinSizes:
    """The budget's static fixed point (proposal-sampler-eval §1 "min_size"), cached per vocabulary
    object (and `leaf_ok`). `leaf_ok[s]`, when given, says whether a leaf can stand at slot `s` once
    the leaf categories have narrowed it (`leafcat.LeafCats.leaf_possible`); it can only REMOVE a
    leaf D10 allows, never add one, so the budget never counts on a leaf the mask forbids.

        hole_min[s]    = min( 1 if a leaf is legal at s,  min_{c ∈ allowed_cons[s]} cons_min[s, c] )
        cons_min[s, c] = 1 + Σ_{child ∈ expand(c, s)} ( cons_min[child.slot, child.auto] if auto
                                                         else hole_min[child.slot] )

    iterated from `INF` until nothing moves: every value only falls, and a value is final once the
    least tree attaining it is found, so the rounds are bounded by that tree's depth. `expand` is
    called once per legal pair (1.93M on the built sidecar; the distinct child lists number 3,305),
    the rounds then run in numpy over pair arrays."""
    lk = None if leaf_ok is None else tuple(bool(x) for x in leaf_ok)
    if lk is not None and len(lk) != vocab.n_slots:
        raise TreeSampleError(f"leaf_ok has {len(lk)} entries, the vocabulary {vocab.n_slots} slots")
    hit = _MIN_CACHE.get((id(vocab), lk))
    if hit is not None and hit[0] is vocab:
        return hit[1]
    import numpy as np

    n_s, n_c = vocab.n_slots, vocab.n_cons
    sig_of: dict[tuple, int] = {}
    ps, pc, pg = [], [], []
    for s in range(n_s):
        for c in sorted(vocab.allowed_cons[s]):
            spec = vocab.expand(int(c), s)
            g = sig_of.setdefault(spec, len(sig_of))
            ps.append(s)
            pc.append(int(c))
            pg.append(g)
    ps_a, pc_a, pg_a = (np.asarray(x, dtype=np.int64) for x in (ps, pc, pg))
    sigs = [None] * len(sig_of)
    for spec, g in sig_of.items():
        sigs[g] = [(int(cs.slot), int(cs.auto)) for cs in spec]
    leaf = np.array([bool(vocab.allowed_leaf[s] & {LEAF_TOKEN, LEAF_CONST}) and (lk is None or lk[s])
                     for s in range(n_s)])
    hole = np.where(leaf, 1, INF).astype(np.int64)
    cmin = np.full((n_s, n_c), INF, dtype=np.int64)
    rounds = 0
    while True:
        rounds += 1
        cost = np.empty(len(sigs), dtype=np.int64)
        for g, kids in enumerate(sigs):
            tot = 1
            for slot, auto in kids:
                tot += int(cmin[slot, auto]) if auto >= 0 else int(hole[slot])
                if tot >= INF:
                    tot = INF
                    break
            cost[g] = tot
        new_c = np.full((n_s, n_c), INF, dtype=np.int64)
        new_c[ps_a, pc_a] = cost[pg_a]
        new_h = np.where(leaf, 1, INF).astype(np.int64)
        if len(ps_a):
            np.minimum.at(new_h, ps_a, new_c[ps_a, pc_a])
        if np.array_equal(new_c, cmin) and np.array_equal(new_h, hole):
            break
        cmin, hole = new_c, new_h
    out = MinSizes(hole_min=torch.from_numpy(hole), cons_min=torch.from_numpy(cmin), n_rounds=rounds)
    _MIN_CACHE[(id(vocab), lk)] = (vocab, out)
    return out


# ══ the result ══════════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class TreeSampled:
    """One call's draws (module docstring, "THE RESULT")."""

    #: `(B, ln)` — each row's final canvas in pre-order (training canvas ids).
    y: Tensor
    #: per row `{"tree": {...}, "status", "n_nodes", "n_steps"}`.
    trees: list[dict[str, Any]]
    steps_taken: int
    #: bug counters — 0 by construction (module docstring).
    illegal: int = 0
    canvas_overflow: int = 0
    #: commits re-drawn because an earlier commit of the same step spent the budget they assumed.
    redrawn: int = 0
    #: Σ over steps of the rows the decoder ran on (finished rows are dropped; the cost measure).
    decoded_rows: int = 0
    statuses: dict[str, int] = field(default_factory=dict)

    @property
    def batch(self) -> int:
        return int(self.y.shape[0])


# ══ one row ════════════════════════════════════════════════════════════════════════════════════════
class _Row:
    """One growing tree and its bookkeeping. `lb` is the budget's lower bound (module docstring)."""

    def __init__(self, root_slot: int, hole_min: Sequence[int], seed: int, draw: int) -> None:
        self.t = _canvas.PartialTree(cons=[-1], leaf_kind=[LEAF_NONE], leaf_val=[0], parent=[-1],
                                     child=[0], slot=[int(root_slot)], after=[-1], auto=[False],
                                     revealed=[False], meta={})
        self.hole_min = hole_min
        self.lb = int(hole_min[int(root_slot)])
        self.seed = int(seed)
        self.draw = int(draw)
        self.status: str | None = None
        self.n_steps = 0
        #: per node, its children in creation (= child-index) order: an escape node's span
        self.kids: list[list[int]] = [[]]

    def open_holes(self) -> list[int]:
        t = self.t
        return [v for v in range(t.n_nodes) if not t.revealed[v]]

    def _add(self, parent: int, child: int, slot: int, after: int, auto: int) -> int:
        t = self.t
        w = t.n_nodes
        t.cons.append(int(auto) if auto >= 0 else -1)
        t.leaf_kind.append(LEAF_NONE)
        t.leaf_val.append(0)
        t.parent.append(int(parent))
        t.child.append(int(child))
        t.slot.append(int(slot))
        t.after.append(int(after))
        t.auto.append(auto >= 0)
        t.revealed.append(auto >= 0)
        self.kids.append([])
        self.kids[int(parent)].append(w)
        return w

    def _open(self, vocab: TreeVocab, v: int) -> int:
        """Create v's children (v's constructor is set) — autos revealed and opened in turn. Returns
        the change in `lb` the new nodes bring: 1 per auto node, `hole_min` per new hole."""
        t = self.t
        add = 0
        prev = -1
        for j, cs in enumerate(vocab.expand(int(t.cons[v]), int(t.slot[v]))):
            w = self._add(v, j, cs.slot, prev if cs.chained else -1, cs.auto)
            if cs.auto >= 0:
                add += 1 + self._open(vocab, w)
            else:
                add += int(self.hole_min[cs.slot])
            prev = w
        return add

    def commit(self, vocab: TreeVocab, layout: TreeLayout, k: int, v: int, o: int,
               self_id: int) -> None:
        """Commit output index `o` at hole `v`: a constructor (opens its children) or a leaf."""
        t = self.t
        base = layout.v_out + int(k)
        t.revealed[v] = True
        self.lb -= int(self.hole_min[t.slot[v]]) - 1
        if o >= base:
            t.cons[v] = o - base
            # each new hole enters at `hole_min`, each auto node at 1 plus its own children
            self.lb += self._open(vocab, v)
        else:
            t.cons[v] = -1
            t.leaf_val[v] = int(o)
            t.leaf_kind[v] = (LEAF_CONST if (o >= layout.vocab_size or o == self_id)
                              else LEAF_TOKEN)

    def pre_order_arrays(self) -> dict[str, list]:
        """The tree's arrays renumbered to pre-order (`types.TreeExample`'s convention)."""
        t = self.t
        order = _canvas._preorder(t)
        new = {v: i for i, v in enumerate(order)}
        return {"cons": [t.cons[v] for v in order], "leaf_kind": [t.leaf_kind[v] for v in order],
                "leaf_val": [t.leaf_val[v] for v in order],
                "parent": [new[t.parent[v]] if t.parent[v] >= 0 else -1 for v in order],
                "child": [t.child[v] for v in order], "slot": [t.slot[v] for v in order],
                "after": [new[t.after[v]] if t.after[v] >= 0 else -1 for v in order],
                "auto": [bool(t.auto[v]) for v in order]}


# ══ the sampler ═════════════════════════════════════════════════════════════════════════════════════
class TreeSampler:
    """Grow one tree per batch row (module docstring). Construction is cheap except `min_sizes`,
    computed once per vocabulary object and cached.

    `vocab` is the sidecar's `TreeVocab`; `layout` the model's `TreeLayout` (its `n_cons` must be
    the vocabulary's — D25); `self_id` the view tokenizer's `⟨self⟩`. `max_steps` defaults to `ln`.
    """

    is_tree = True

    def __init__(self, vocab: TreeVocab, layout: TreeLayout, *, policy: str = DEFAULT_POLICY,
                 temperature: float = DEFAULT_TEMPERATURE, max_steps: int | None = None,
                 ln: int = 1024, self_id: int | None = None, n_special: int = N_SPECIAL,
                 root_slot: int | None = None, bos_id: int = PROOF_ID, mask_id: int = MASK_ID,
                 pad_id: int = PAD_ID, leaf_cats: Any = None,
                 core: Sequence[Any] | None = None, legality: TreeLegality | None = None) -> None:
        if policy not in POLICIES:
            raise TreeSampleError(f"policy {policy!r} must be one of {POLICIES}")
        if not temperature >= 0.0:
            raise TreeSampleError(f"temperature {temperature} must be >= 0")
        if int(layout.n_cons) != int(vocab.n_cons):
            raise TreeSampleError(f"the layout has n_cons = {layout.n_cons}, the vocabulary "
                                  f"{vocab.n_cons} (D25: n_cons comes from the sidecar's TreeVocab)")
        self.vocab = vocab
        self.layout = layout
        self.policy = str(policy)
        self.temperature = float(temperature)
        self.ln = int(ln)
        self.max_steps = int(max_steps) if max_steps else self.ln
        if self.max_steps < 1:
            raise TreeSampleError(f"max_steps {max_steps} must be >= 1")
        if legality is not None:
            if leaf_cats is not None or core is not None:
                raise TreeSampleError("pass `legality` OR `leaf_cats`/`core`, not both: the "
                                      "legality already carries them (D27)")
            if self_id is not None and int(self_id) != legality.self_id:
                raise TreeSampleError(f"self_id {self_id} is not the legality's {legality.self_id}")
            self_id = legality.self_id
        self.self_id = SELF_ID if self_id is None else int(self_id)
        self.bos_id, self.mask_id, self.pad_id = int(bos_id), int(mask_id), int(pad_id)
        if root_slot is None:
            from scmd.data.tree.canon import ROOT_SLOT
            if ROOT_SLOT not in vocab.slot_keys:
                raise TreeSampleError(f"the vocabulary has no root slot {ROOT_SLOT!r}")
            root_slot = vocab.slot_keys.index(ROOT_SLOT)
        self.root_slot = int(root_slot)
        if legality is None:
            legality = tree_legality(vocab, layout, self_id=self.self_id, n_special=n_special,
                                     core=core, leaf_cats=leaf_cats)
        elif (tuple(legality.tables["allowed_cons"].shape) != (vocab.n_slots, vocab.n_cons)
              or len(legality.token_class) != layout.v_out):
            raise TreeSampleError("the legality was built for another vocabulary or layout")
        #: D27: the tables training's `TreeSource` builds by the same function (`tree_legality`)
        self.legality = legality
        #: RENDER-SAFE mode (module docstring, "WHAT THE RENDERER CAN WRITE"): per-slot leaf
        #: categories, and the escape grammar each `sample` call must then bring
        self.leaf_cats = leaf_cats = legality.leaf_cats
        self._grammar = None
        self.escape_slot = -1 if leaf_cats is None else int(leaf_cats.escape_slot)
        self.tables = legality.tables
        self.sizes = min_sizes(vocab, None if leaf_cats is None else leaf_cats.leaf_possible(vocab))
        root_min = int(self.sizes.hole_min[self.root_slot])
        if root_min > self.ln:
            raise TreeSampleError(f"no tree of the root slot fits ln = {self.ln} (least {root_min})")
        self._shift = None
        if self.policy == "preorder":
            from scmd.model.tree_objective import TreeArObjective
            self._shift = TreeArObjective(layout=layout, tables=self.tables, bos_id=self.bos_id,
                                          mask_id=self.mask_id)

    # ── the legality of a set of positions ───────────────────────────────────────────────────────
    def _mask(self, slots: list[int], rows: list[_Row], hole_mins: list[int], k: int,
              real: Tensor, nodes: list[int] | None = None) -> Tensor:
        """`(N, V_out + K + n_cons)` bool: D10 (narrowed by the leaf categories in render-safe
        mode) ∧ real pointer slots ∧ budget ∧, at an escape leaf, the escape grammar — at N
        positions (`nodes[i]` the hole at position i, needed for the escape grammar)."""
        lay = self.layout
        st = torch.as_tensor(slots, dtype=torch.long)
        legal = _canvas.legal_mask(st, self.tables, lay, k)
        legal[:, lay.v_out:lay.v_out + k] &= real
        room = torch.as_tensor([self.ln - r.lb + h for r, h in zip(rows, hole_mins)],
                               dtype=torch.long).unsqueeze(1)
        legal[:, lay.v_out + k:] &= self.sizes.cons_min[st] <= room
        legal[:, :lay.v_out + k] &= room >= 1
        if self._grammar is not None and nodes is not None:
            for i, (s, r, v) in enumerate(zip(slots, rows, nodes)):
                if int(s) == self.escape_slot:
                    legal[i, :lay.v_out + k] &= self._escape_ok(r, v, lay.v_out + k)
        return legal

    def _escape_ok(self, r: _Row, v: int, n_ids: int) -> Tensor:
        """`(n_ids,)` bool: the ids `scmd.model.syntax.ViewGrammar`'s l1 hole grammar admits at
        escape leaf `v`, over the escape NODE's leaves in order (module docstring, "ESCAPES"): the
        committed ones as they are, the open ones masked, and the node's last leaf the stream's end,
        so the node closes every hole it opens."""
        t = r.t
        span = [w for w in r.kids[t.parent[v]] if t.slot[w] == self.escape_slot]
        y = torch.as_tensor([[int(t.leaf_val[w]) if t.revealed[w] else 0 for w in span]],
                            dtype=torch.long)
        masked = torch.as_tensor([[not t.revealed[w] for w in span]], dtype=torch.bool)
        return self._grammar.allowed_at(y, masked, torch.as_tensor([span.index(v)]), n_ids)[0]

    def _draw(self, logits: Tensor, legal: Tensor, us: list[float]) -> tuple[list[int], list[float]]:
        """Masked draws at N positions: `(ids, untempered confidence of each id)`."""
        masked = logits.double().masked_fill(~legal, float("-inf"))
        probs = torch.softmax(masked, dim=-1)
        if self.temperature == 0.0:
            ids = masked.argmax(-1).tolist()
        else:
            tp = torch.softmax(masked / self.temperature, dim=-1)
            ids = [inverse_cdf(tp[i], us[i]) for i in range(tp.shape[0])]
        conf = [float(probs[i, o]) for i, o in enumerate(ids)]
        return ids, conf

    # ── the trajectory ───────────────────────────────────────────────────────────────────────────
    def sample(self, model: Any, batch: Mapping[str, Any], generator: torch.Generator | None = None,
               *, seed: int | None = None, draw_index: Sequence[int] | None = None,
               grammar: Any = None, **extra: Any) -> TreeSampled:
        """Grow `B` trees (module docstring). `batch` carries the encoder keys (`collate_v5e`'s);
        any `proof` / tree key in it is ignored. Row `i`'s draws use `(seed, draw_index[i])`:
        `seed` defaults to `generator.initial_seed()` (the flat path seeds one generator per target
        with `target_seed(draw_seed, key)`) and then 0; `draw_index` to `range(B)`. Nothing is drawn
        from `generator` — its seed is read, so a caller's generator state is untouched."""
        if extra:
            raise TreeSampleError(f"TreeSampler.sample takes no {sorted(extra)}")
        safe = getattr(self, "leaf_cats", None) is not None
        if safe and grammar is None:
            raise TreeSampleError("a render-safe TreeSampler (leaf_cats) needs the example's escape "
                                  "grammar (`grammar=`, `scmd.eval.v5e_draw.view_grammar`): without it "
                                  "an escape can end with a template short of its names")
        if not safe and grammar is not None:
            raise TreeSampleError("TreeSampler.sample takes no grammar without leaf_cats: the escape "
                                  "grammar is the render-safe sampler's, and ignored it would mislabel "
                                  "the draw")
        self._grammar = grammar.to("cpu") if safe else None
        require_arm(model, causal=self.policy == "preorder", who=f"TreeSampler[{self.policy}]")
        cfg = getattr(model, "cfg", None)
        if cfg is not None and hasattr(cfg, "require_tree_vocab"):
            cfg.require_tree_vocab(n_cons=self.vocab.n_cons, n_slots=self.vocab.n_slots)
        if seed is None:
            seed = int(generator.initial_seed()) if generator is not None else 0
        b = int(batch["target"].shape[0])
        draws = list(range(b)) if draw_index is None else [int(x) for x in draw_index]
        if len(draws) != b:
            raise TreeSampleError(f"{len(draws)} draw indices for a batch of {b}")
        k = int(batch["premise"].shape[1])
        device = batch["target"].device
        real_slots = batch["premise_mask"].to(torch.bool).cpu()
        lay = self.layout
        hole_min = self.sizes.hole_min.tolist()
        rows = [_Row(self.root_slot, hole_min, seed, d) for d in draws]

        enc_batch = {key: val for key, val in batch.items()
                     if key not in ("proof",) and not key.startswith("canvas")}
        enc_batch["canvas"] = torch.zeros((b, self.ln), dtype=torch.long, device=device)
        from scmd.model.tree_objective import encode_tree_batch
        with torch.no_grad():
            enc = encode_tree_batch(model, enc_batch)
        compact = (getattr(enc, "mem_block_mask", None) is None
                   and __import__("dataclasses").is_dataclass(enc))
        illegal = overflow = redrawn = decoded = 0
        step = 0
        with torch.no_grad():
            while step < self.max_steps:
                live = [i for i, r in enumerate(rows) if r.status is None and r.open_holes()]
                for i, r in enumerate(rows):
                    if r.status is None and not r.open_holes():
                        r.status = "ok"
                if not live:
                    break
                step += 1
                run = live if compact else [i for i, r in enumerate(rows)]
                feats = [_canvas.features(rows[i].t, lay, k=k, ln=rows[i].t.n_nodes,
                                          mask_id=self.mask_id, pad_id=self.pad_id) for i in run]
                tb = self._stack(feats, device)
                if self._shift is not None:
                    tb = self._shift.shifted(tb)
                e = enc
                if compact and len(run) != b:
                    from scmd.model.sample import _rows_of
                    e = _rows_of(enc, torch.as_tensor(run, device=device), b)
                logits = model.decode_tree(e, tb)
                decoded += len(run)
                want = lay.v_out + k + lay.n_cons
                if logits.dim() != 3 or int(logits.shape[-1]) != want:
                    raise TreeSampleError(f"decode_tree returned {tuple(logits.shape)}; expected "
                                          f"(…, V_out + K + n_cons = {want})")
                logits = logits.float().cpu()
                for j, i in enumerate(run):
                    r = rows[i]
                    if r.status is not None or not r.open_holes():
                        continue
                    r.n_steps += 1
                    bad, rd = self._step_row(r, logits[j], feats[j]["node_of_pos"].tolist(), k,
                                             real_slots[i], step)
                    redrawn += rd
                    if bad:
                        illegal += 1
                        r.status = "illegal"
                    elif r.t.n_nodes > self.ln:
                        overflow += 1
                        r.status = "canvas_overflow"
            for r in rows:
                if r.status is None:
                    r.status = "ok" if not r.open_holes() else "step_cap"
        return self._result(rows, step, illegal, overflow, redrawn, decoded)

    def _stack(self, feats: list[dict[str, Any]], device: Any) -> dict[str, Tensor]:
        """The live rows' feature arrays, padded to the longest canvas, as `decode_tree` reads them."""
        import numpy as np
        L = max(len(f["canvas"]) for f in feats)
        out: dict[str, Tensor] = {}
        for key in ("canvas", "canvas_mask", "depth", "child", "parent_cons", "slot", "path",
                    "parent_pos"):
            parts = []
            for f in feats:
                a = f[key]
                n = len(a)
                if n < L:
                    fill = (self.pad_id if key == "canvas" else -1 if key == "parent_pos"
                            else False if key == "canvas_mask" else 0)
                    pad = np.full((L - n,) + a.shape[1:], fill, dtype=a.dtype)
                    a = np.concatenate([a, pad], axis=0)
                parts.append(a)
            out[key] = torch.from_numpy(np.stack(parts)).to(device)
        return out

    def _step_row(self, r: _Row, logits: Tensor, node_of_pos: list[int], k: int, real: Tensor,
                  step: int) -> tuple[bool, int]:
        """One step of one row: draw, select, settle. Returns `(illegal, redrawn)`."""
        t = r.t
        avail = _canvas.available(t)
        if not avail:  # pragma: no cover — open holes always leave one available (series-parallel)
            raise TreeContractError("a row with open holes has no available hole")
        pos = {v: p for p, v in enumerate(node_of_pos) if v >= 0}
        pol = self.policy
        if pol == "frontier-random":
            u = counter_uniform(r.seed, r.draw, step, -1, salt=1)
            draw_at = [avail[min(int(u * len(avail)), len(avail) - 1)]]
        elif pol == "preorder":
            draw_at = [min(avail, key=pos.__getitem__)]
        else:
            draw_at = sorted(avail, key=pos.__getitem__)
        hm = [int(r.hole_min[t.slot[v]]) for v in draw_at]
        legal = self._mask([t.slot[v] for v in draw_at], [r] * len(draw_at), hm, k, real, draw_at)
        if not bool(legal.any(dim=-1).all()):
            return True, 0
        us = [counter_uniform(r.seed, r.draw, step, v) for v in draw_at]
        rows_logits = logits[[pos[v] for v in draw_at]]
        ids, conf = self._draw(rows_logits, legal, us)
        order = sorted(range(len(draw_at)), key=lambda i: (-conf[i], pos[draw_at[i]]))
        if pol == "sequential":
            order = order[:1]
        elif pol == "confidence-topq":
            q = math.ceil(len(avail) / max(1, self.max_steps - step + 1))
            order = order[:q]
        redrawn = 0
        for n, i in enumerate(order):
            v, o = draw_at[i], ids[i]
            if n:  # an earlier commit of this step may have spent the budget this draw assumed
                lg = self._mask([t.slot[v]], [r], [hm[i]], k, real, [v])
                if not bool(lg.any()):
                    return True, redrawn
                if not bool(lg[0, o]):
                    o = self._draw(rows_logits[i:i + 1], lg, [us[i]])[0][0]
                    redrawn += 1
            r.commit(self.vocab, self.layout, k, v, int(o), self.self_id)
        return False, redrawn

    def _result(self, rows: list[_Row], step: int, illegal: int, overflow: int, redrawn: int,
                decoded: int) -> TreeSampled:
        lay = self.layout
        y = torch.full((len(rows), self.ln), self.pad_id, dtype=torch.long)
        trees = []
        statuses: dict[str, int] = {}
        for i, r in enumerate(rows):
            n = r.t.n_nodes
            if n <= self.ln:
                f = _canvas.features(r.t, lay, k=0, ln=self.ln, mask_id=self.mask_id,
                                     pad_id=self.pad_id)
                y[i] = torch.from_numpy(f["canvas"])
            trees.append({"tree": r.pre_order_arrays(), "status": r.status, "n_nodes": n,
                          "n_steps": r.n_steps})
            statuses[r.status] = statuses.get(r.status, 0) + 1
        return TreeSampled(y=y, trees=trees, steps_taken=step, illegal=illegal,
                           canvas_overflow=overflow, redrawn=redrawn, decoded_rows=decoded,
                           statuses=statuses)


def tree_sha(tree: Mapping[str, Sequence[Any]]) -> str:
    """sha256 of a `TreeSampled.trees[i]["tree"]` document, canonical JSON (sorted keys, no
    spaces): the identity a draw record carries in place of a proof text's sha."""
    import hashlib
    import json
    doc = {key: [int(x) for x in tree[key]] for key in sorted(tree)}
    return hashlib.sha256(json.dumps(doc, sort_keys=True, separators=(",", ":"))
                          .encode("utf-8")).hexdigest()


__all__ = ["DEFAULT_POLICY", "DEFAULT_TEMPERATURE", "INF", "MinSizes", "POLICIES", "SELF_ID",
           "STATUSES", "TreeLegality", "TreeSampleError", "TreeSampled", "TreeSampler",
           "counter_uniform", "id_classes", "inverse_cdf", "min_sizes", "render_safe_tables",
           "tree_legality", "tree_sha"]
