"""V-C3a's mention graph, measured on the v6b encode view (WP-S2, 2026-10-26): the design pass's figures.

    PYTHONNOUSERSITE=1 python tools/measure/v6_mgraph_density.py \\
        [--config configs/pilot40m-v6.toml] [--rows 2000] [--seed 1] [--epoch 0] [--check-view] \\
        [--out /data/scmd/scratch/v6/science/wp-s2/density/density.json]

WHAT IT MEASURES. `--rows` train rows of the config's view (a `random.Random(--seed)` sample of the
train universe), each assembled at `--epoch` with the run's load seed (`--seed`, as `run.seed`), and
the graph read off the assembled ids by `scmd.train.slot_graph_probe.reference_adjacency` — the CPU
reference the model's own graph is tested equal to (`tests/unit/test_train_v6_mgraph_real_view.py`),
cut at the model's `Lp` / `Lt`. `--check-view` also derives it from the view's holes
(`view_adjacency`) and counts disagreements. Edges are DIRECTED (`i -> j`: slot `i` names slot `j`).

  * `ex_with_edge`           share of examples with at least one edge;
  * `edges_mean` / `_median` directed edges per example;
  * `density_pooled`         Σ edges / Σ n(n−1) over examples; `density_mean` the per-example mean;
  * `target_mentions_slot`   share of examples whose target names at least one slot;
  * `gold_gold_edge`         among examples with >= 2 gold slots, the share with a gold -> gold edge;
  * CONTEXT-STATUS EXPOSURE: within each example, the AUC of IN-DEGREE (how many other slots name
    a slot) for gold slots against every other slot, and against distractor slots only — the
    probability a random gold slot has the higher in-degree, ties at 1/2, averaged over examples
    (`auc_*_mean`) and over all pooled pairs (`auc_*_pooled`), with `folded = max(a, 1 − a)`. An AUC
    far from 1/2 means in-degree alone separates gold from context: a graph the block can read as
    a STATUS tell rather than as composition.

The design pass's figures (the brief, 2,000 train rows, seed 1, epoch 0): 100% of examples with an
edge; 154 edges per example (median 156); density 0.040; the target names a slot in 99.45%; a
gold -> gold edge in 40.6% of examples with >= 2 gold slots; in-degree AUC gold vs all others 0.17
(0.83 folded), gold vs distractor 0.53-0.55. Reads the view only (no model, no GPU).
"""
from __future__ import annotations

import argparse
import json
import random
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))


def _auc(pos: Sequence[float], neg: Sequence[float]) -> tuple[float, int]:
    """`(P(pos > neg) + P(tie)/2, n_pairs)` by counting — exact, O(|pos|·|neg|), small here."""
    num, n = 0.0, 0
    for p in pos:
        for q in neg:
            num += 1.0 if p > q else (0.5 if p == q else 0.0)
            n += 1
    return (num / n if n else float("nan")), n


def measure(src: Any, rows: Sequence[int], *, epoch: int, lp: int, lt: int,
            check_view: bool = False) -> dict[str, Any]:
    from scmd.train.slot_graph_probe import reference_adjacency, view_adjacency

    lay = src.layout
    edges_per, dens, n_slots = [], [], []
    pairs_tot = edges_tot = 0
    with_edge = tmen_any = 0
    gg_elig = gg_hit = 0
    auc_o, auc_d = [], []
    pooled = {"o": [0.0, 0], "d": [0.0, 0]}
    view_mismatch = 0
    for r in rows:
        a = src.assemble(int(r), epoch=epoch)
        edges, tmen = reference_adjacency(a, lay, lp, lt)
        if check_view:
            ve, vt = view_adjacency(src.shard, a, lp, lt)
            view_mismatch += int(ve != edges or vt != tmen)
        n = len(a.slot_consts)
        e = len(edges)
        n_slots.append(n)
        edges_per.append(e)
        pairs = n * (n - 1)
        pairs_tot += pairs
        edges_tot += e
        dens.append(e / pairs if pairs else 0.0)
        with_edge += e > 0
        tmen_any += bool(tmen)
        gold = [j for j, t in enumerate(a.tiers) if t == "gold"]
        gs = set(gold)
        if len(gold) >= 2:
            gg_elig += 1
            gg_hit += any(i in gs and j in gs for i, j in edges)
        indeg = [0] * n
        for _i, j in edges:
            indeg[j] += 1
        g_deg = [indeg[j] for j in gold]
        others = [indeg[j] for j in range(n) if j not in gs]
        dist = [indeg[j] for j, t in enumerate(a.tiers) if t == "distractor"]
        for key, neg, acc in (("o", others, auc_o), ("d", dist, auc_d)):
            v, m = _auc(g_deg, neg)
            if m:
                acc.append(v)
                pooled[key][0] += v * m
                pooled[key][1] += m

    def fold(x: float) -> float:
        return max(x, 1.0 - x)

    out: dict[str, Any] = {
        "n_rows": len(rows),
        "slots_mean": statistics.fmean(n_slots),
        "ex_with_edge": with_edge / len(rows),
        "edges_mean": statistics.fmean(edges_per),
        "edges_median": statistics.median(edges_per),
        "density_pooled": edges_tot / pairs_tot if pairs_tot else 0.0,
        "density_mean": statistics.fmean(dens),
        "target_mentions_slot": tmen_any / len(rows),
        "gold_gold_edge": gg_hit / gg_elig if gg_elig else float("nan"),
        "gold_gold_eligible": gg_elig,
    }
    for key, acc, name in (("o", auc_o, "gold_vs_others"), ("d", auc_d, "gold_vs_distractors")):
        mean = statistics.fmean(acc) if acc else float("nan")
        pool = pooled[key][0] / pooled[key][1] if pooled[key][1] else float("nan")
        out[f"auc_{name}_mean"] = mean
        out[f"auc_{name}_pooled"] = pool
        out[f"auc_{name}_mean_folded"] = fold(mean)
        out[f"auc_{name}_pooled_folded"] = fold(pool)
        out[f"auc_{name}_examples"] = len(acc)
    if check_view:
        out["view_reference_mismatched_rows"] = view_mismatch
    return out


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(REPO / "configs" / "pilot40m-v6.toml"))
    ap.add_argument("--rows", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--epoch", type=int, default=0)
    ap.add_argument("--check-view", action="store_true")
    ap.add_argument("--out", default="")
    a = ap.parse_args(argv)

    from scmd.common.paths import load_host_config
    from scmd.model.scmd import TIERS
    from scmd.train.run import RunSpec
    from scmd.train.v5e import V5eSource

    t0 = time.time()
    spec = RunSpec.load(Path(a.config), [f"seed={a.seed}"])
    cfg = TIERS[spec.model_tier]
    src = V5eSource.from_host(load_host_config(), spec, device="cpu")
    rows = random.Random(a.seed).sample(list(src.universe), a.rows)
    res = measure(src, rows, epoch=a.epoch, lp=int(cfg.lp), lt=int(cfg.lt), check_view=a.check_view)
    doc = {"tool": "tools/measure/v6_mgraph_density.py", "config": str(a.config), "shard": spec.shard,
           "view_id": spec.view_id, "seed": a.seed, "epoch": a.epoch, "model_tier": spec.model_tier,
           "lp": int(cfg.lp), "lt": int(cfg.lt), "wall_s": round(time.time() - t0, 1), **res}
    text = json.dumps(doc, indent=1, sort_keys=True)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
