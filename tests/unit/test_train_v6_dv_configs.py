"""A6's configs (`configs/pilot40m-v6-dv.toml`, `micro-v6-dv.toml`; X-083, WP-E3): what each differs
from its A0 rung in — EXACTLY the model tier, the shard, the view (and, through the view's artifact,
the tokenizer) — which is why A6 is NOT a one-knob arm (ruling R5) — and that the placeholders refuse.
Kept in its own file beside `test_train_v6_configs.py` so the v6 re-pin (WP-L) and this land apart.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from scmd.train import run as R

CONFIGS = Path(__file__).resolve().parents[2] / "configs"
#: (A6 config, its A0 rung, the A6 tier)
PAIRS = (("pilot40m-v6-dv", "pilot40m-v6-none", "pilot_v6_dv"), ("micro-v6-dv", "micro-v6", "micro_v6_dv"))
#: The resolved keys an A6 config differs from its A0 rung in, and nothing else.
A6_DIFF = ["data.shard", "data.view_id", "run.model_tier", "run.tier"]


def _spec(name: str) -> R.RunSpec:
    return R.RunSpec.load(CONFIGS / f"{name}.toml", ["seed=1"])


def _flat(d, pre=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(_flat(v, f"{pre}{k}."))
        else:
            out[f"{pre}{k}"] = v
    return out


@pytest.mark.parametrize("a6, a0, tier", PAIRS)
def test_a6_differs_from_a0_in_the_model_tier_the_shard_and_the_view_only(a6, a0, tier):
    x, y = _flat(_spec(a0).resolved), _flat(_spec(a6).resolved)
    assert sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k)) == A6_DIFF
    s = _spec(a6)
    assert (s.model_tier, s.shard) == (tier, "corpus_v6_ml_view_dv")
    assert s.tokenizer == "cst2k", "the A6 tokenizer is the VIEW's artifact (cst2k_v6dv), under the same key"
    # R5: more than one knob — the matched-pair diff names the model tier, so A6 is never read as a
    # one-mechanism arm against A0
    assert R.matched_pair_diff(_spec(a0), s), "A6 and A0 are not a matched pair"
    # A0's objective (eos terminator, pad_weight 0.1) is what DvObjective takes
    obj = R._objective_for(s)
    assert type(obj).__name__ == "DvObjective" and obj.eos_terminator and obj.pad_weight == 0.1


@pytest.mark.parametrize("a6, a0, tier", PAIRS)
def test_the_a6_tier_is_the_dv_tier_at_the_views_capacity(a6, a0, tier):
    import json

    from scmd.model.scmd import TIERS
    cfg = TIERS[_spec(a6).model_tier]
    cap = json.loads((CONFIGS.parent / "config" / "views" / "dv_capacity.json").read_text())
    view = (CONFIGS.parent / "config" / "views" / "v6a-ml-cst2k-dv-encode.toml").read_text()
    assert cfg.dv and cfg.dynamic_size == cap["dynamic_size"] == 2048 and "capacity = 2048" in view
    assert cfg.index_pool == 0 and cfg.n_core == 0 and cfg.r9_calibrate and cfg.init_std == 0.02


@pytest.mark.parametrize("a6", [p[0] for p in PAIRS])
def test_the_a6_view_id_placeholder_refuses(a6):
    from scmd.train.v5e import V5eError, check_view_id
    s = _spec(a6)
    assert s.view_id == "placeholder:the-a6-dv-view-is-not-built-yet"
    with pytest.raises(V5eError, match="is not a view_id"):
        check_view_id(s.view_id, {"view": {"view_id": "a" * 64}}, shard=s.shard)


def test_no_host_admits_an_a6_tier_yet():
    import tomllib
    tiers = {_spec(p[0]).tier for p in PAIRS}
    for host in (CONFIGS.parent / "config" / "hosts").glob("*.toml"):
        allowed = tomllib.loads(host.read_text(encoding="utf-8")).get("gpu", {}).get("tiers_allowed", [])
        assert not (set(allowed) & tiers), f"{host.name} admits {sorted(set(allowed) & tiers)}"
