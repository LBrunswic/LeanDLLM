"""The v6 training source on the REAL encode view (measure tier: it reads `<shard_root>/<data.shard>`
of `configs/pilot40m-v6.toml` — corpus_v6b_ml_view since the v6b re-pin, WP-P7; read from the config,
never restated): `V5eSource.from_host` for `configs/pilot40m-v6.toml` assembles and
collates real rows at `pilot_v6` on the CPU, in single-K micro-batches as the K-bucketed stream serves
them, and every batch meets the model's contract — int64 ids, the premise axis at the batch's bucket,
pointer labels below `V_out` plus the example's real slot count (`check_v5e_batch`, which the source
runs on every batch). Every synthetic-source test stops short of this seam (WP-M V04-02).

`SCMD_V6_REAL_VIEW_ROWS` sets how many train rows are drawn (default 256; `all` is O3(b)'s full pass
over every train row, ~10 min of `final_k` alone).
"""
from __future__ import annotations

import os
import random
from collections import Counter
from pathlib import Path

import pytest

pytestmark = pytest.mark.measure

CONFIGS = Path(__file__).resolve().parents[2] / "configs"
ROWS = os.environ.get("SCMD_V6_REAL_VIEW_ROWS", "256")
MICRO = 8


def test_the_v6_source_assembles_and_collates_real_rows_at_pilot_v6(host_cfg, artifact_sha):
    import torch

    from scmd.train import run as R
    from scmd.train import v5e as V
    spec = R.RunSpec.load(CONFIGS / "pilot40m-v6.toml", ["seed=1"])
    root = Path(host_cfg.shard_root) / spec.shard
    for p in (root / "manifest.json", root / "splits.json"):
        if not p.is_file():
            pytest.fail(f"the `measure` tier needs {p}. A missing artifact for a SELECTED tier is a "
                        "session error, not a skip.")
    artifact_sha(root / "manifest.json")
    artifact_sha(root / "splits.json")
    assert spec.model_tier == "pilot_v6" and spec.k_bucket
    src = V.V5eSource.from_host(host_cfg, spec, device="cpu")
    assert src.check and src.refuse_truncation and len(src.universe) == spec.n_examples
    lay, buckets = src.layout, sorted(src.asm.buckets)
    rows = list(src.universe) if ROWS == "all" else random.Random(spec.seed).sample(list(src.universe), int(ROWS))
    src.set_epoch(0)
    by_k: dict[int, list[int]] = {}
    for r in rows:
        by_k.setdefault(src.final_k(0, r), []).append(r)
    assert set(by_k) <= set(buckets), (sorted(by_k), buckets)
    served, pointers = Counter(), 0
    for k, rs in sorted(by_k.items()):
        for b0 in range(0, len(rs), MICRO):
            idx = rs[b0:b0 + MICRO]
            dev = src(idx)                         # collate_v5e + check_v5e_batch, then torch
            for key in V.BATCH_KEYS:
                want = torch.bool if key.endswith("_mask") else torch.int64
                assert dev[key].dtype == want, (key, dev[key].dtype)
            assert dev["premise"].shape[:2] == (len(idx), k), (k, tuple(dev["premise"].shape))
            proof, pmask, real = dev["proof"], dev["proof_mask"], dev["premise_mask"]
            for b in range(len(idx)):
                n_real = int(real[b].sum())
                assert 0 < n_real <= k
                ids = proof[b][pmask[b]]
                ptr = ids[ids >= lay.v_out]
                assert (ptr < lay.v_out + n_real).all(), (idx[b], ptr.max().item(), lay.v_out, n_real)
                pointers += int(ptr.numel())
            served[k] += len(idx)
    assert sum(served.values()) == len(rows) and pointers > 0
    # a target or proof cut on an encode view raises inside `collate`; what is counted is the rest
    assert src.stats["examples"] == len(rows)
    assert {k: src.stats[f"batches_k{k}"] for k in served} == {k: -(-n // MICRO) for k, n in served.items()}
