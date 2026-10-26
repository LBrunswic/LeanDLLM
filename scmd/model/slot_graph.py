"""V-C3a: the premise–premise MENTION GRAPH as a slot-level attention bias (WP-S2, 2026-10-26).

WHAT THIS IS, AND WHY IT IS THIS
────────────────────────────────
The science audit (`scmd-science-audit-2026-10-24` §2.2, §2.4, §3.4) found that the v6 view carries
dependency structure only IMPLICITLY: slot `i`'s statement names slot `j`'s constant through a shared
index token (`η_h`, or a core token under `core_shown`), and late anchoring then adds slot `j`'s
vector at that position of the decoder's memory. That is a one-hop LINK the decoder can read token
by token; nothing anywhere sees the relation as an EDGE — no order, no direction, no depth, no
"slot 3 is mentioned by eleven others". Its hypothesis is that composing premises needs that
structure. V-C3a is the contrast that tests it: A0 with ONE change, a single attention block over the
`K` pooled slot vectors whose logits are biased by the mention graph.

THE GRAPH IS THE MODEL'S OWN, READ FROM THE IDS IT ALREADY MATCHES
──────────────────────────────────────────────────────────────────
There is no batch channel, no collate key and no view field. `SetEncoder._index_positions` already
builds, for every slot-memory position, the one-hot `match[b, p, j]` "position `p` names the constant
slot `j` shows" — that is how late anchoring finds the vector to add. The adjacency is that match
reduced over each slot's positions (`mention_adjacency`):

    A[b, i, j] = any_{p in slot i, live} match[b, p, j],   i != j

so "slot `i`'s tokens mention slot `j`'s handle" (or, under `core_shown`, slot `j`'s core token) is
EXACTLY the set of positions anchoring would route slot `j`'s vector to. `T[b, j]`, "the target
mentions slot `j`", is the same reduction over the target. A diagonal entry (a slot's own handle,
which every slot opens with) is not an edge.

THE BLOCK (`SlotMentionBias`)
─────────────────────────────
After slot pooling and BEFORE late anchoring, so the refined vectors reach everything that reads
`pooled`: the anchors in the target stream and the slot memory, the pointer key, and the decoder's
`pointer_input` / `core_input`. Pre-LayerNorm; Q, K, V projections `d -> 64` (8 heads x 8); scores
`QKᵀ/√8` plus

  * a per-head additive bias from `Embedding(5, 8)` over the edge type of `(query i, key j)`:
    none · i→j (the query mentions the key) · j→i (the key mentions the query) · mutual · self;
  * a per-head key bias `b_T[h]` on every key the target mentions;

padded keys masked (each query also always sees itself, so no row is all-masked and nothing is
NaN), then `64 -> d` out, ZERO-INITIALISED, and `pooled' = pooled + Δ` on the real slots only (a
padded slot keeps its pooled vector — exactly zero — bit for bit). The out projection at zero makes
the block the identity at init, so step 0 is A0's function at the same seed and R9 is untouched.

Attention is two explicit `einsum`s and a `softmax`, not SDPA: `K <= 128`, so the cost is nothing,
the backward is deterministic on CPU and CUDA (bitwise resume needs it), and Inductor fuses it
without a kernel-selection question.

THE TWO MODES (`SLOT_GRAPHS`)
─────────────────────────────
`"mention_bias"` is the arm. `"attend"` is its GRAPH-BLIND TWIN: the same block with the bias and
`b_T` fixed at zero, which prices the added CROSS-SLOT CAPACITY so the arm-vs-twin contrast reads the
graph's effect alone. The twin does not CREATE the edge table or `b_T` (rather than creating them and
freezing them): the function is the same — a bias that is identically zero — and it keeps the
twin's checkpoint distinguishable from the arm's by its tensors (`scmd.eval.smoke.tier_of_checkpoint`
reads `mgraph.edge.weight`), at a cost of 48 fewer parameters than the arm (5 x 8 + 8). Q, K, V and
out are drawn in the same order from the same derived generator in both modes, so the twin and the arm
start from identical weights at one `init_seed`.

THE K-AXIS RULE HOLDS. Every parameter is `(64, d)`, `(d, 64)`, `(5, 8)`, `(8,)` or `(d,)`; the
adjacency is an input. `ScmdConfig` refuses a `k_max` equal to 64, 8 or 5 (`SMALL`'s d = 48 lesson).
"""
from __future__ import annotations

import contextlib
from typing import Final, Iterator

import torch
from torch import Tensor, nn

#: The legal values of `ScmdConfig.slot_graph`. `"none"` builds nothing (every pre-V-C3a model, bit
#: for bit); the other two build `SlotMentionBias` in that mode. Pinned by
#: `tests/fixtures/slot_graphs_prereg.json`: a mode not named there is not an arm.
SLOT_GRAPHS: Final[tuple[str, ...]] = ("none", "mention_bias", "attend")
#: The block's attention width and head count — DESIGN CHOICES (the brief's "d_attn 64, one block"),
#: open for the maintainer, not measurements. 8 x 8: a head of 8 dims is enough to carry a slot's
#: identity against ~128 others, and the whole block is 0.28% of the pilot's parameters.
D_ATTN: Final[int] = 64
N_HEADS: Final[int] = 8
HEAD_DIM: Final[int] = D_ATTN // N_HEADS
#: The edge type of an ordered pair `(query i, key j)`: no mention; `i` mentions `j`; `j` mentions
#: `i`; both; and the diagonal. Directed on purpose: "a lemma I cite" and "a lemma that cites me" are
#: different roles in a proof, and the five types cost 40 parameters.
EDGE_NONE: Final[int] = 0
EDGE_OUT: Final[int] = 1
EDGE_IN: Final[int] = 2
EDGE_MUTUAL: Final[int] = 3
EDGE_SELF: Final[int] = 4
EDGE_TYPES: Final[tuple[str, ...]] = ("none", "i->j", "j->i", "mutual", "self")
N_EDGE_TYPES: Final[int] = len(EDGE_TYPES)


def check_mode(mode: str) -> str:
    if mode not in SLOT_GRAPHS:
        raise ValueError(f"slot_graph {mode!r} must be one of {SLOT_GRAPHS}")
    return mode


# ══ the graph ════════════════════════════════════════════════════════════════════════════════════
def mention_adjacency(match: Tensor, live: Tensor, slot_mask: Tensor, target_match: Tensor,
                      target_live: Tensor) -> tuple[Tensor, Tensor]:
    """The mention graph from the encoder's own one-hot matches: `(A, T)`.

    `match` `(B, K·Lp, K)` bool — slot-memory position `p` (of slot `p // Lp`) names the constant
    slot `j` shows (`SetEncoder._index_positions`' third output, OR'd with the core-token match under
    `core_shown`); `live` `(B, K·Lp)` — the real token positions; `slot_mask` `(B, K)`;
    `target_match` `(B, Lt, K)` and `target_live` `(B, Lt)` the same for the target.

    Returns `A` `(B, K, K)` bool, `A[b, i, j]` = slot `i`'s live tokens mention slot `j` (`i != j`,
    both real), and `T` `(B, K)` bool, the target's live tokens mention slot `j` (real). Boolean
    reductions only: no sync, no data-dependent shape, nothing for `torch.compile` to break on."""
    b, n, k = match.shape
    if k < 1 or n % k:
        raise ValueError(f"match is {tuple(match.shape)}: its position axis is not K·Lp for K = {k}")
    if live.shape != (b, n) or slot_mask.shape != (b, k):
        raise ValueError(f"live {tuple(live.shape)} / slot_mask {tuple(slot_mask.shape)} do not "
                         f"match {tuple(match.shape)}")
    if target_match.shape[0] != b or target_match.shape[2] != k \
            or target_live.shape != target_match.shape[:2]:
        raise ValueError(f"target_match {tuple(target_match.shape)} / target_live "
                         f"{tuple(target_live.shape)} do not match {(b, '?', k)}")
    lp = n // k
    hit = (match & live.unsqueeze(-1)).view(b, k, lp, k).any(dim=2)
    eye = torch.eye(k, dtype=torch.bool, device=match.device)
    real = slot_mask.unsqueeze(-1) & slot_mask.unsqueeze(-2)
    adj = hit & real & ~eye
    tmen = (target_match & target_live.unsqueeze(-1)).any(dim=1) & slot_mask
    return adj, tmen


def edge_types(adj: Tensor) -> Tensor:
    """`(B, K, K)` bool adjacency -> `(B, K, K)` int64 edge type of `(query i, key j)`."""
    k = adj.shape[-1]
    t = adj.to(torch.long) * EDGE_OUT + adj.transpose(-1, -2).to(torch.long) * EDGE_IN
    eye = torch.eye(k, dtype=torch.bool, device=adj.device)
    return torch.where(eye, torch.full_like(t, EDGE_SELF), t)


# ══ the block ════════════════════════════════════════════════════════════════════════════════════
class SlotMentionBias(nn.Module):
    """One attention block over the pooled slot vectors, its logits biased by the mention graph.

    `forward(pooled, slot_mask, adj, tmen) -> pooled'` with `pooled` `(B, K, d)`, `slot_mask`
    `(B, K)` bool, `adj` `(B, K, K)` bool and `tmen` `(B, K)` bool (`mention_adjacency`).

    Built WITHOUT torch's default init (`skip_init`: no global RNG) and drawn here, in sorted-name
    order, from the caller's `generator`: `k`, `q`, `v` ~ N(0, `init_std`); `out`, the edge table and
    `b_T` zero; the LayerNorm `(1, 0)`. There is no constructor that leaves a weight uninitialised.
    """

    def __init__(self, d: int, *, mode: str, generator: torch.Generator, init_std: float) -> None:
        super().__init__()
        if check_mode(mode) == "none":
            raise ValueError("slot_graph='none' builds no block; SlotMentionBias needs "
                             "'mention_bias' or 'attend'")
        self.mode, self.d = mode, int(d)
        skip = torch.nn.utils.skip_init
        self.ln = nn.LayerNorm(d)
        self.q = skip(nn.Linear, d, D_ATTN, bias=False)
        self.k = skip(nn.Linear, d, D_ATTN, bias=False)
        self.v = skip(nn.Linear, d, D_ATTN, bias=False)
        self.out = skip(nn.Linear, D_ATTN, d, bias=False)
        if mode == "mention_bias":
            self.edge = skip(nn.Embedding, N_EDGE_TYPES, N_HEADS)
            self.target_bias = nn.Parameter(torch.zeros(N_HEADS))
        #: The diagnostics probe's seam (`capturing`): None on every training and sampling call.
        self.capture: dict[str, Tensor] | None = None
        with torch.no_grad():
            for name in ("k", "q", "v"):                       # sorted, as the shared draw is
                getattr(self, name).weight.normal_(0.0, float(init_std), generator=generator)
            self.out.weight.zero_()
            if mode == "mention_bias":
                self.edge.weight.zero_()

    @staticmethod
    def expected_params(d: int, *, mode: str) -> int:
        """LayerNorm `2d` + Q, K, V `3·64·d` + out `64·d` (+ the edge table `5·8` and `b_T` `8` in
        `"mention_bias"`): 132,144 at d = 512 and 66,096 at d = 256; the twin has 48 fewer."""
        if check_mode(mode) == "none":
            return 0
        n = 2 * d + 4 * D_ATTN * d
        return n + (N_EDGE_TYPES * N_HEADS + N_HEADS if mode == "mention_bias" else 0)

    @contextlib.contextmanager
    def capturing(self) -> Iterator[dict[str, Tensor]]:
        """`with block.capturing() as cap:` — every forward inside records its inputs and
        intermediates into `cap` (detached). The diagnostics probe's seam
        (`scmd.train.slot_graph_probe`), used on an EAGER encode under `no_grad`; outside it
        `capture` is None and the forward records nothing."""
        if self.capture is not None:
            raise RuntimeError("SlotMentionBias.capturing() is not re-entrant")
        cap: dict[str, Tensor] = {}
        self.capture = cap
        try:
            yield cap
        finally:
            self.capture = None

    def bias(self, adj: Tensor, tmen: Tensor) -> Tensor | None:
        """`(B, h, K, K)` additive logit bias, or None in the graph-blind twin."""
        if self.mode != "mention_bias":
            return None
        e = self.edge(edge_types(adj)).permute(0, 3, 1, 2)
        return e + self.target_bias.view(1, N_HEADS, 1, 1) * tmen.unsqueeze(1).unsqueeze(1).to(e.dtype)

    def forward(self, pooled: Tensor, slot_mask: Tensor, adj: Tensor, tmen: Tensor) -> Tensor:
        b, k, d = pooled.shape
        if slot_mask.shape != (b, k) or adj.shape != (b, k, k) or tmen.shape != (b, k):
            raise ValueError(f"pooled {tuple(pooled.shape)}, slot_mask {tuple(slot_mask.shape)}, "
                             f"adj {tuple(adj.shape)}, tmen {tuple(tmen.shape)} disagree")
        x = self.ln(pooled)
        q = self.q(x).view(b, k, N_HEADS, HEAD_DIM).transpose(1, 2)
        kk = self.k(x).view(b, k, N_HEADS, HEAD_DIM).transpose(1, 2)
        v = self.v(x).view(b, k, N_HEADS, HEAD_DIM).transpose(1, 2)
        qk = torch.einsum("bhid,bhjd->bhij", q, kk) * (HEAD_DIM ** -0.5)
        bias = self.bias(adj, tmen)
        scores = qk if bias is None else qk + bias
        eye = torch.eye(k, dtype=torch.bool, device=pooled.device)
        # Real keys, plus the query's own position: a padded query then still has one key, so no
        # row is all `-inf` (its Δ is discarded below either way).
        keys = (slot_mask.unsqueeze(1) | eye).unsqueeze(1)
        attn = torch.softmax(scores.masked_fill(~keys, float("-inf")), dim=-1)
        o = torch.einsum("bhij,bhjd->bhid", attn.to(v.dtype), v).transpose(1, 2).reshape(b, k, D_ATTN)
        delta = self.out(o)
        cap = self.capture
        if cap is not None:
            cap.update(pooled=pooled.detach(), slot_mask=slot_mask.detach(), adj=adj.detach(),
                       tmen=tmen.detach(), qk=qk.detach(), attn=attn.detach(),
                       delta=delta.detach(), **({} if bias is None else {"bias": bias.detach()}))
        return torch.where(slot_mask.unsqueeze(-1), pooled + delta.to(pooled.dtype), pooled)


__all__ = ["D_ATTN", "EDGE_IN", "EDGE_MUTUAL", "EDGE_NONE", "EDGE_OUT", "EDGE_SELF", "EDGE_TYPES",
           "HEAD_DIM", "N_EDGE_TYPES", "N_HEADS", "SLOT_GRAPHS", "SlotMentionBias", "check_mode",
           "edge_types", "mention_adjacency"]
