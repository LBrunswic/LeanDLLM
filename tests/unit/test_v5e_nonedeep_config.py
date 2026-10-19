"""[S43h] arm 3's run config (`configs/pilot40m-v5e-nonedeep.toml`): the `none` arm on the deep view.

It must differ from `pilot40m-v5e-none.toml` in `run.tier` and `data.shard` / `data.view_id` /
`data.n_examples` ALONE — the model tier, the objective, the optimiser, the geometry and the
seeds are [S43f]'s `none` pair's, which is the comparator and is reused — and the six [S43f] run
hashes stay where the runs recorded them (`test_v5e_foundation_arm.py` pins those)."""
from __future__ import annotations

from pathlib import Path

from scmd.train import run as R
from scmd.train import v5e as V

CONFIGS = Path(__file__).resolve().parents[2] / "configs"
DEEP_VIEW_ID = "b47d6f497cc61bbb586427499aac64dada92dec4e6d01e0b6ba1fc01511e7dfd"


def _flat(d, pre=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(_flat(v, f"{pre}{k}."))
        else:
            out[f"{pre}{k}"] = v
    return out


def test_nonedeep_differs_from_none_in_tier_and_view_alone():
    for seed in (1, 2):
        a = _flat(R.RunSpec.load(CONFIGS / "pilot40m-v5e-none.toml", [f"seed={seed}"]).resolved)
        b = _flat(R.RunSpec.load(CONFIGS / "pilot40m-v5e-nonedeep.toml", [f"seed={seed}"]).resolved)
        diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
        assert set(diff) <= {"run.tier", "run.model_tier", "data.shard", "data.view_id",
                             "data.n_examples"}, diff
        assert {"run.tier", "data.shard", "data.view_id"} <= set(diff)
        assert b["run.tier"] == "pilot40m-v5e-nonedeep" and b["data.shard"] == "corpus_v5e_ml_view_deep"
        assert b["data.view_id"] == DEEP_VIEW_ID and b["data.n_examples"] == 161461


def test_nonedeep_trains_the_none_arm():
    spec = R.RunSpec.load(CONFIGS / "pilot40m-v5e-nonedeep.toml", ["seed=1"])
    # the none MODEL under arm 3's own name, so no record reads `none` (the comparator)
    from scmd.model.scmd import PILOT_V5E, TIERS
    assert spec.model_tier == "pilot_v5e_deep" and V.arm_of(spec.model_tier) == "none_deep"
    assert TIERS[spec.model_tier] == PILOT_V5E
