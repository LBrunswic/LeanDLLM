"""V-C3a's mention graph on the REAL v6b encode view (measure tier; WP-S2, 2026-10-26).

The view is `configs/pilot40m-v6.toml`'s `data.shard` (corpus_v6b_ml_view since WP-P7), read from the
config and never restated, built through `V5eSource.from_host` at the V-C3a model tier — its `small`
rung (`small_v6_mgraph`): the graph is a function of the ids and the id layout, which every v6 rung
shares (vocabulary, core, `k_max`, H, `Lt`, `Lp`), so the width only sets how long the encode takes.
On `SCMD_V6_MGRAPH_ROWS` train rows (default 256, a seed-1 sample, epoch 0, the run's load seed):

  * the graph the MODEL builds (`Encoded.slot_adj`, and the target-mention vector the block reads)
    equals BOTH CPU references (`scmd.train.slot_graph_probe`): the assembled ids, and the view's
    holes cut at `Lp` / `Lt` — row by row, edge by edge;
  * at least 99% of rows have an edge (the design pass measured 100% on 2,000 rows).

A missing view is a session ERROR, never a skip: the `measure` tier was selected.
"""
from __future__ import annotations

import os
import random
from pathlib import Path

import pytest

pytestmark = pytest.mark.measure

CONFIGS = Path(__file__).resolve().parents[2] / "configs"
ROWS = int(os.environ.get("SCMD_V6_MGRAPH_ROWS", "256"))
MICRO = 8


def test_the_model_s_mention_graph_is_both_references_on_real_v6b_rows(host_cfg, artifact_sha):
    import torch

    from scmd.model.objective import encode_batch
    from scmd.model.scmd import Scmd, TIERS
    from scmd.train import run as R
    from scmd.train import slot_graph_probe as P
    from scmd.train import v5e as V

    spec = R.RunSpec.load(CONFIGS / "pilot40m-v6.toml", ["seed=1", "run.model_tier=small_v6_mgraph"])
    root = Path(host_cfg.shard_root) / spec.shard
    for p in (root / "manifest.json", root / "splits.json"):
        if not p.is_file():
            pytest.fail(f"the `measure` tier needs {p}. A missing artifact for a SELECTED tier is a "
                        "session error, not a skip.")
    artifact_sha(root / "manifest.json")
    artifact_sha(root / "splits.json")
    src = V.V5eSource.from_host(host_cfg, spec, device="cpu")
    cfg = TIERS["small_v6_mgraph"]
    assert cfg.slot_graph == "mention_bias" and cfg.core_shown
    lay, lp, lt = src.layout, int(cfg.lp), int(cfg.lt)
    torch.manual_seed(0)
    m = Scmd(cfg).eval()
    rows = random.Random(spec.seed).sample(list(src.universe), ROWS)
    src.set_epoch(0)
    by_k: dict[int, list[int]] = {}
    for r in rows:
        by_k.setdefault(src.final_k(0, r), []).append(r)
    n_rows = with_edge = n_edges = n_core_edges = 0
    for _k, rs in sorted(by_k.items()):
        for a in range(0, len(rs), MICRO):
            idx = rs[a:a + MICRO]
            batch = src(idx)
            with torch.no_grad(), m.mgraph.capturing() as cap:
                enc = encode_batch(m, batch)
            for b, r in enumerate(idx):
                asm = src.assemble(r, epoch=0)
                ref_e, ref_t = P.reference_adjacency(asm, lay, lp, lt)
                view_e, view_t = P.view_adjacency(src.shard, asm, lp, lt)
                n_real = int(batch["premise_mask"][b].sum())
                got_e = {(i, j) for i, j in enc.slot_adj[b, :n_real, :n_real].nonzero().tolist()}
                got_t = {int(j) for j in cap["tmen"][b].nonzero().flatten().tolist()}
                assert got_e == ref_e, (r, sorted(got_e ^ ref_e)[:10])
                assert ref_e == view_e, (r, sorted(ref_e ^ view_e)[:10])
                assert got_t == ref_t == view_t, (r, got_t ^ ref_t, ref_t ^ view_t)
                keys = P.slot_keys(asm, lay)
                n_core_edges += sum(1 for _i, j in got_e if keys[j] is not None and keys[j] < lay.v_out)
                n_rows += 1
                with_edge += bool(got_e)
                n_edges += len(got_e)
    assert n_rows == ROWS
    assert with_edge >= 0.99 * n_rows, f"{with_edge} of {n_rows} rows have an edge"
    assert n_edges > 0 and n_core_edges > 0, "no edge into a core-headed slot: core_shown untested"
