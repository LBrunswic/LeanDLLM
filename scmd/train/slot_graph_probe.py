"""V-C3a's diagnostics: what the mention-graph block reads and what it does with it (WP-S2, 2026-10-26).

TWO CPU REFERENCES FOR THE GRAPH, NEITHER OF THEM THE MODEL'S CODE
──────────────────────────────────────────────────────────────────
The model builds its graph from the one-hot match late anchoring already computes
(`scmd.model.slot_graph.mention_adjacency`). Comparing that with itself would prove nothing, so the
graph is re-derived twice, independently, and the measure tier checks the model against both on real
rows (`tests/unit/test_train_v6_mgraph_real_view.py`):

  * `reference_adjacency(assembled, layout, lp, lt)` — from the ASSEMBLED ids, in plain Python: slot
    `j`'s key is its own handle token `index_base + h_j`, or, for a slot that shows an ambient core
    constant (`core_shown`: handle −1, opening with its core id), that core id; `i -> j` iff slot `i`'s
    first `lp` ids contain slot `j`'s key, `i != j`. `T[j]` iff the target's first `lt` ids do.
  * `view_adjacency(shard, assembled, lp, lt)` — from the VIEW, before any id is filled: slot `i`'s
    stream is `shard.u("view", c_i)` with one hole per constant it mentions (`view_holes`), and
    `i -> j` iff `c_j` fills one of its holes inside the first `lp` positions; `T[j]` iff `c_j` fills
    a target hole inside the first `lt`. It reads the view through `Shard2`'s existing readers and
    edits nothing (the v6b FREEZE).

Where the two references disagree with each other, the ASSEMBLY broke a contract (a shown constant
filled with `⟨c⟩`, NC-18's `anon_on_shown_constant`); where the model disagrees with both, the model
reads the wrong graph.

THE IN-RUN PROBE
────────────────
`MgraphProbe` encodes a FIXED batch — `PROBE_ROWS` train rows, evenly spaced over the source's train
universe (no RNG is drawn to pick them), assembled at epoch 0 — through a COPY of the training source
(its `stats`, `shapes`, `canvases`, own-length cache and assembler counters fresh, so the training
source's bookkeeping does not move), eagerly (`Scmd.encode` unbound: never a compiled entry point)
under `no_grad` in eval mode, with the block's `capturing()` seam on, `PROBE_CHUNK` rows at a time.
It reads the raw training weights, not the EMA: the question is what the block that is being trained
does. Five rows per read (`Runner._maybe_mgraph` logs them through `log_eval`):

  * `mgraph_out_ratio`    ‖Δ‖ / ‖pooled‖ over real slots — is the block doing anything at all
                          (exactly 0 at init: its `out` projection is zero);
  * `mgraph_bias_ratio`   rms(edge bias + b_T) / rms(QKᵀ/√8) over real (query, key) pairs — how loud
                          the graph is against content (0 for the graph-blind twin, by definition);
  * `mgraph_edge_lift`    attention mass on a query's graph neighbours ÷ their share of its keys —
                          1.0 when attention ignores the graph;
  * `mgraph_edge_density` directed edges ÷ ordered pairs of real slots;
  * `mgraph_ex_with_edge` the share of probe examples with at least one edge.

An empty graph at the start of a run is REFUSED (`ProbeError`, re-raised by the runner as a
`RunError`): a V-C3a arm whose graph is empty trains A0 plus a graph-blind block and reports it as
the arm.
"""
from __future__ import annotations

import copy
import math
from collections import Counter
from typing import Any, Final, Mapping, Sequence

#: The probe batch: 64 train rows, encoded 16 at a time (a 64 x 128-slot batch at `Lp = 256` is
#: ~2M premise tokens; 16 keeps the read's activations a quarter of that under `no_grad`).
PROBE_ROWS: Final[int] = 64
PROBE_CHUNK: Final[int] = 16
#: The five rows `Runner._maybe_mgraph` writes, in this order.
ROW_NAMES: Final[tuple[str, ...]] = ("mgraph_out_ratio", "mgraph_bias_ratio", "mgraph_edge_lift",
                                     "mgraph_edge_density", "mgraph_ex_with_edge")


class ProbeError(ValueError):
    """The probe cannot read this run: an empty graph, or a source it has no copy rule for."""


# ══ the two references ═══════════════════════════════════════════════════════════════════════════
def slot_keys(assembled: Any, layout: Any) -> list[int | None]:
    """Each slot's KEY id: `index_base + handle`, or the core id a core-headed slot opens with
    (`core_shown`: handle −1), or None for a slot with neither (which no id can then mention)."""
    out: list[int | None] = []
    for j, h in enumerate(assembled.slot_handle):
        if int(h) >= 0:
            out.append(int(layout.index_base) + int(h))
            continue
        head = int(assembled.premises[j][0]) if len(assembled.premises[j]) else -1
        out.append(head if int(layout.vocab_size) <= head < int(layout.v_out) else None)
    return out


def reference_adjacency(assembled: Any, layout: Any, lp: int, lt: int) -> tuple[set, set]:
    """`({(i, j)}, {j})` — the edges and the target-mentioned slots — from assembled ids alone."""
    keys = slot_keys(assembled, layout)
    where = {k: j for j, k in enumerate(keys) if k is not None}
    edges: set[tuple[int, int]] = set()
    for i, toks in enumerate(assembled.premises):
        for t in toks[:lp]:
            j = where.get(int(t))
            if j is not None and j != i:
                edges.add((i, j))
    tmen = {where[int(t)] for t in assembled.target[:lt] if int(t) in where}
    return edges, tmen


def view_adjacency(shard: Any, assembled: Any, lp: int, lt: int) -> tuple[set, set]:
    """`({(i, j)}, {j})` from the view's holes (`view_holes` and `target_holes`) cut at `lp` / `lt`
    positions, intersected with the example's slot constants. Reads `Shard2` only."""
    import numpy as np

    from scmd.data.view.shard2 import HOLE_ID

    slot_of = {int(c): j for j, c in enumerate(assembled.slot_consts)}

    def mentioned(ids: Any, holes: Any, cap: int) -> list[int]:
        pos = np.flatnonzero(np.asarray(ids) == HOLE_ID)
        hs = np.asarray(holes)
        if len(pos) != len(hs):
            raise ProbeError(f"{len(pos)} hole positions for {len(hs)} holes")
        return [int(c) for p, c in zip(pos.tolist(), hs.tolist()) if p < cap]

    edges: set[tuple[int, int]] = set()
    for i, c in enumerate(assembled.slot_consts):
        for m in mentioned(shard.u("view", int(c)), shard.u("view_holes", int(c)), lp):
            j = slot_of.get(m)
            if j is not None and j != i:
                edges.add((i, j))
    row = int(assembled.i)
    tmen = {slot_of[m] for m in mentioned(shard.ex("target", row), shard.ex("target_holes", row), lt)
            if m in slot_of}
    return edges, tmen


# ══ the statistics ═══════════════════════════════════════════════════════════════════════════════
def summarize(cap: Mapping[str, Any]) -> dict[str, float]:
    """Sufficient statistics of ONE captured forward (`SlotMentionBias.capturing`), as sums so chunks
    add: Σ‖Δ‖² / Σ‖pooled‖² over real slots; Σ bias² / Σ (QKᵀ/√8)² / count over real (query, key)
    pairs x heads; Σ neighbour mass / Σ neighbour share over (real query with ≥ 1 neighbour, head);
    and the graph's edges, ordered real pairs, examples and examples with an edge."""
    import torch

    real = cap["slot_mask"]
    rf = real.to(torch.float64)
    pf = (real.unsqueeze(-1) & real.unsqueeze(-2)).unsqueeze(1).to(torch.float64)
    adj = cap["adj"]
    nb = adj | adj.transpose(-1, -2)
    n_nb = nb.sum(-1).to(torch.float64)
    n_keys = real.sum(-1, keepdim=True).to(torch.float64).clamp(min=1.0)
    hf = ((n_nb > 0) & real).unsqueeze(1).to(torch.float64)                # (B, 1, K)
    attn = cap["attn"].to(torch.float64)                                   # (B, h, K, K)
    heads = int(attn.shape[1])
    mass = (attn * nb.unsqueeze(1).to(torch.float64)).sum(-1)              # (B, h, K)
    bias = cap.get("bias")
    n_real = rf.sum(-1)
    return {
        "delta_sq": float((cap["delta"].to(torch.float64).pow(2).sum(-1) * rf).sum()),
        "pooled_sq": float((cap["pooled"].to(torch.float64).pow(2).sum(-1) * rf).sum()),
        "bias_sq": 0.0 if bias is None else float((bias.to(torch.float64).pow(2) * pf).sum()),
        "qk_sq": float((cap["qk"].to(torch.float64).pow(2) * pf).sum()),
        "pairs": float(pf.sum() * heads),
        "nb_mass": float((mass * hf).sum()),
        "nb_share": float(((n_nb / n_keys).unsqueeze(1) * hf).sum() * heads),
        "edges": float(adj.sum()),
        "slot_pairs": float((n_real * (n_real - 1.0)).sum()),
        "examples": float(real.shape[0]),
        "ex_with_edge": float(adj.flatten(1).any(-1).sum()),
    }


def add_stats(a: Mapping[str, float], b: Mapping[str, float]) -> dict[str, float]:
    return {k: float(a.get(k, 0.0)) + float(b.get(k, 0.0)) for k in set(a) | set(b)}


def ratios(s: Mapping[str, float]) -> dict[str, float]:
    """The five `ROW_NAMES` from summed `summarize` statistics. Every denominator is guarded to a
    0.0 that is then the honest reading (no real slot, no pair, no neighbour)."""
    def div(a: float, b: float) -> float:
        return a / b if b > 0 else 0.0
    return {
        "mgraph_out_ratio": div(math.sqrt(s["delta_sq"]), math.sqrt(s["pooled_sq"])),
        "mgraph_bias_ratio": div(math.sqrt(div(s["bias_sq"], s["pairs"])),
                                 math.sqrt(div(s["qk_sq"], s["pairs"]))),
        "mgraph_edge_lift": div(s["nb_mass"], s["nb_share"]),
        "mgraph_edge_density": div(s["edges"], s["slot_pairs"]),
        "mgraph_ex_with_edge": div(s["ex_with_edge"], s["examples"]),
    }


# ══ the probe ════════════════════════════════════════════════════════════════════════════════════
def probe_rows(source: Any, n: int = PROBE_ROWS) -> list[int]:
    """`min(n, |universe|)` rows evenly spaced over the source's train universe (all rows when it
    has none) — no RNG, and not the first `n` of a file-ordered universe."""
    universe = getattr(source, "universe", None)
    rows = list(range(int(source.n_examples))) if universe is None else [int(i) for i in universe]
    if not rows:
        raise ProbeError("the source has no train rows to probe")
    m = min(int(n), len(rows))
    return [rows[(i * len(rows)) // m] for i in range(m)]


def probe_source(source: Any) -> Any:
    """A copy of `source` whose bookkeeping is its own, at epoch 0. A rule per source type, and a
    refusal for any other: a probe that shared the training source's counters would move what the
    run reports about its own batches (`Runner._per_example_cost` reads `shapes` / `canvases`)."""
    from scmd.train.run import SyntheticSource
    from scmd.train.v5e import V5eSource

    if isinstance(source, V5eSource):
        p = copy.copy(source)
        p.stats, p.shapes, p.canvases = Counter(), [], []
        p._own_len = dict(source._own_len)
        p.asm = copy.copy(source.asm)
        p.asm.stats = Counter()
        p.set_epoch(0)
        return p
    if isinstance(source, SyntheticSource):
        return copy.copy(source)                  # pure in the example index: nothing to isolate
    raise ProbeError(f"the mention-graph probe has no copy rule for a {type(source).__name__}; "
                     "V-C3a trains on a v6 view (V5eSource) or the synthetic source")


class _Eager:
    """`model` as `encode_batch` sees it, with `encode` the UNBOUND `Scmd.encode` — so a model whose
    `encode` was replaced by `torch.compile` is still read eagerly, and the probe never traces."""

    def __init__(self, model: Any) -> None:
        self.cfg = model.cfg
        self._m = model

    def encode(self, *a: Any, **kw: Any) -> Any:
        return type(self._m).encode(self._m, *a, **kw)


class MgraphProbe:
    """The fixed probe batch of a V-C3a run, and `read(model)` -> `(rows, stats)`."""

    def __init__(self, source: Any, *, n_rows: int = PROBE_ROWS, chunk: int = PROBE_CHUNK) -> None:
        self.source = source
        self.rows = probe_rows(source, n_rows)
        self.chunk = int(chunk)

    def read(self, model: Any) -> tuple[dict[str, float], dict[str, float]]:
        import torch

        from scmd.model.objective import encode_batch

        if getattr(model.cfg, "slot_graph", "none") == "none":
            raise ProbeError("the mention-graph probe reads a model built with slot_graph on")
        src = probe_source(self.source)
        stats: dict[str, float] = {}
        was = model.training
        model.eval()
        try:
            with torch.no_grad():
                for a in range(0, len(self.rows), self.chunk):
                    batch = src(self.rows[a:a + self.chunk])
                    with model.mgraph.capturing() as cap:
                        encode_batch(_Eager(model), batch)
                    stats = add_stats(stats, summarize(cap))
        finally:
            model.train(was)
        return ratios(stats), stats


def check_not_empty(stats: Mapping[str, float], *, step: int) -> None:
    if not stats.get("edges", 0.0):
        raise ProbeError(
            f"the mention graph of the probe batch ({int(stats.get('examples', 0))} train rows at "
            f"epoch 0) has NO edge at step {step}: the block would read a graph-blind input and the "
            "run would be A0 plus capacity reported as V-C3a. Check that the view writes index "
            "tokens for shown constants (anchoring's match) before spending the run")


__all__ = ["MgraphProbe", "PROBE_CHUNK", "PROBE_ROWS", "ProbeError", "ROW_NAMES", "add_stats",
           "check_not_empty", "probe_rows", "probe_source", "ratios", "reference_adjacency",
           "slot_keys", "summarize", "view_adjacency"]
