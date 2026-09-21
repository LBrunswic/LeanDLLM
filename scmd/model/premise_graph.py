"""The premise-slot refiners — S30's two architecture channels, behind one registry.

WHAT THIS IS, AND WHAT IT DELIBERATELY IS NOT
─────────────────────────────────────────────
Two small modules that refine `Encoded.pooled` — the pointer keys — after `SetEncoder` and before
`PointerHead`, and the `ENCODERS` registry that names the legal combinations. `mem` is never
touched: the decoder's only route to a premise stays its type, exactly as `[S9]` measured it, and
graph/signature information reaches exactly the surface the campaign's hypotheses are about
(`doc/graph-tokenizer-wl.md` §3b: structure is a complement about the DEPENDENCY relation, which
is the pointer head's question, not the decoder's).

`SlotGraphRefiner` is DENSE message passing, not scatter, and that is a measurement-shaped choice:
the graph is 65 fixed nodes (`K_MAX + 1`), so one `(B, 65, 65) @ (B, 65, d)` bmm per round is
microscopic beside the 5,248-key cross-attention, has no data-dependent shapes (compile-safe, no
dynamo graph break), and is permutation-EQUIVARIANT by construction: relabeling slots conjugates
the adjacency (`A -> P A Pᵀ`) and permutes the node states, so the refined states permute with
them — which is what `[S30]`'s `perm_rel_err_max` row asserts in fp64, [S9]'s bar unchanged.

THE K-AXIS RULE HOLDS. Every parameter here is `(d, d)`, `(d, 2d)`, `(d,)` or `(sig_vocab, d)`;
the adjacency and the atom ids are INPUTS. `k_axis_offenders` needs no exemption, and the tests
assert none was needed.

NODE 0 IS THE TARGET AND IT IS EDGELESS. `scmd.data.depgraph` never draws an edge from the
target's own dep row — that row is `gold_deps`, the label. The node exists so the target summary
has a seat in the graph (and so a future, argued-in-writing edge type has a place to land without
a geometry change); with no incident edges its state passes through each round unmixed.
"""
from __future__ import annotations

from typing import Callable, Final, Mapping, Optional

import torch
from torch import Tensor, nn

#: The provisional Erdős–Rényi density of the R9 calibration adjacency for graph tiers. R9 must
#: calibrate against a refiner state real batches actually visit — an empty graph calibrates a
#: model that never runs — and the honest density is the corpus's own premise↔premise rate, which
#: is measured at the S30 screen and lands here with an [m] when it does. Until then this value is
#: PROVISIONAL, and `Scmd.r9_calibration["cal_edge_density"]` records what was actually used, so
#: no committed number depends on it silently.
R9_CAL_EDGE_DENSITY: Final[float] = 0.05


class SlotGraphRefiner(nn.Module):
    """`mp_rounds` of symmetric, degree-normalised message passing over {target + K slots}.

    Per round, with `A` the symmetrised, pad-masked, row-normalised adjacency:

        m = A @ (h W_msg)
        h = LayerNorm(h + [h ; m] W_upd) * node_mask

    The trailing multiply is the pad contract, not a nicety: `Encoded.pooled` is EXACTLY zero for
    a padded slot, and the refiner must return it exactly zero — LayerNorm of a zero row is a
    bias-shaped constant, which would leak a "this slot exists" signal into every pad slot.
    """

    def __init__(self, d: int, *, rounds: int, shared: bool) -> None:
        super().__init__()
        if rounds < 1:
            raise ValueError(f"a graph refiner with {rounds} rounds is the set encoder in a hat")
        self.rounds = rounds
        n_sets = 1 if shared else rounds
        self.msg = nn.ModuleList([nn.Linear(d, d, bias=False) for _ in range(n_sets)])
        self.upd = nn.ModuleList([nn.Linear(2 * d, d, bias=False) for _ in range(n_sets)])
        self.norm = nn.ModuleList([nn.LayerNorm(d) for _ in range(n_sets)])

    @staticmethod
    def expected_params(d: int, *, rounds: int, shared: bool) -> int:
        """`n_sets · (W_msg d² + W_upd 2d² + LayerNorm 2d)` — the formula `[S9]`'s row extends by."""
        n_sets = 1 if shared else rounds
        return n_sets * (3 * d * d + 2 * d)

    def forward(self, pooled: Tensor, slot_mask: Tensor, target_summary: Tensor,
                slot_adj: Tensor) -> tuple[Tensor, Tensor]:
        """`(B,K,d), (B,K) bool, (B,d), (B,K+1,K+1) bool -> refined (pooled, target_summary)`."""
        b, k, d = pooled.shape
        if slot_adj.shape != (b, k + 1, k + 1):
            raise ValueError(f"slot_adj is {tuple(slot_adj.shape)}, geometry says {(b, k + 1, k + 1)}")
        node_mask = torch.cat([slot_mask.new_ones(b, 1), slot_mask], dim=1)      # (B, K+1)
        keep = node_mask.unsqueeze(-1)                                           # (B, K+1, 1)
        a = (slot_adj | slot_adj.transpose(1, 2))
        a = a & node_mask.unsqueeze(1) & node_mask.unsqueeze(2)
        a = a.to(pooled.dtype)
        deg = a.sum(dim=-1, keepdim=True).clamp(min=1.0)
        a = a / deg
        h = torch.cat([target_summary.unsqueeze(1), pooled], dim=1) * keep.to(pooled.dtype)
        for r in range(self.rounds):
            i = r if len(self.msg) > 1 else 0
            m = torch.bmm(a, self.msg[i](h))
            h = self.norm[i](h + self.upd[i](torch.cat([h, m], dim=-1)))
            h = h * keep.to(h.dtype)
        return h[:, 1:, :], h[:, 0, :]


class SigBag(nn.Module):
    """The bag-of-key-symbols channel: sum of atom embeddings per slot, added to the pointer keys.

    The faithful transfer of the proxy's own finding — under masked-mean pooling the premise
    relation is read from the MULTISET of symbols (`doc/graph-tokenizer-wl.md` §2) — injected at
    the head, where the 0.55%-of-tokens pointer channel lives, instead of diluted through the
    decoder's token stream. Row 0 of the embedding is the pad row (`depgraph.SIG_PAD`); it is
    re-zeroed after the global init and `padding_idx` keeps its gradient zero, so a padded atom
    position contributes exactly nothing to a bag.
    """

    def __init__(self, d: int, *, sig_vocab: int) -> None:
        super().__init__()
        if sig_vocab < 2:
            raise ValueError(f"sig_vocab {sig_vocab} leaves no room for a real atom beside the pad")
        self.emb = nn.Embedding(sig_vocab, d, padding_idx=0)

    @staticmethod
    def expected_params(d: int, *, sig_vocab: int) -> int:
        return sig_vocab * d

    def forward(self, slot_sig: Tensor) -> Tensor:
        """`(B, K+1, S) ids -> (B, K+1, d)` bag vectors. Duplicates count — it is a multiset."""
        return self.emb(slot_sig).sum(dim=2)


#: kind -> builder(cfg) or None for the shipped set encoder. The registry the run config's
#: `model_tier` reaches through `TIERS`; the key set is pinned by
#: `tests/fixtures/encoder_kinds_prereg.json`, the `eval/variants.py` discipline — an arm that is
#: not in the fixture is not an arm, however easy `replace()` makes it.
ENCODERS: Final[Mapping[str, Optional[Callable[..., SlotGraphRefiner]]]] = {
    "set": None,
    "gnn_mp": lambda cfg: SlotGraphRefiner(cfg.d, rounds=cfg.mp_rounds, shared=cfg.mp_shared),
}


def resolve(kind: str):
    """The loud lookup. Naming the known keys in the error is the `eval/variants.py` pattern."""
    if kind not in ENCODERS:
        raise ValueError(f"unknown encoder_kind {kind!r}; the pre-registered kinds are "
                         f"{sorted(ENCODERS)} (scmd/model/premise_graph.py ENCODERS)")
    return ENCODERS[kind]
