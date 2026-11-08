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
#: The resolved keys an A6 config differs from its A0 rung in, and nothing else. HONEST ABOUT WHAT IT
#: CANNOT SHOW: everything the model tier switches — R5's no-core, R6's anchors, R7's |D|, R9 restated
#: and R21's cross-attention init 0.1 (`_dv_tier`, `ScmdConfig.cross_att_init_std`) — lives in the TIER,
#: not the config, so it all rides on the one `run.model_tier` key. No config key carries an init
#: (`test_the_a6_tier_is_the_dv_tier_at_the_views_capacity` asserts both halves).
A6_DIFF = ["data.shard", "data.view_id", "run.model_tier", "run.tier"]
#: the PILOT rung's view is BUILT and pinned (2026-11-08): it also differs in the four pins that view's OWN count
#: and split derive (R19: `epoch_schedule(534139, 64)`; WPM-069's split sha). The micro rung's view is not built.
PINNED = {"pilot40m-v6-dv"}
A6_DIFF_PINNED = sorted(A6_DIFF + ["ckpt.every_steps", "data.n_examples", "data.splits_sha256",
                                   "optim.schedule_total_steps"])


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
    assert sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k)) == (A6_DIFF_PINNED if a6 in PINNED else A6_DIFF)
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
    for spec in ("v6a-ml-cst2k-dv-encode.toml", "v6b-ml-cst2k-dv-encode.toml"):    # v6b: WP-P4
        view = (CONFIGS.parent / "config" / "views" / spec).read_text()
        assert "capacity = 2048" in view, spec
    assert cfg.dv and cfg.dynamic_size == cap["dynamic_size"] == 2048
    assert cfg.index_pool == 0 and cfg.n_core == 0 and cfg.r9_calibrate and cfg.init_std == 0.02
    # R21: the cross-attention init is the TIER's; no config key can carry an init
    assert cfg.cross_att_init_std == 0.1
    assert not [k for k in _flat(_spec(a6).resolved) if "init_std" in k or "cross_att_init" in k]


@pytest.mark.parametrize("a6, a0, tier", PAIRS)
def test_a6_inherits_its_a0_rungs_v6b_pins_and_schedule_until_its_own_view_is_built(a6, a0, tier):
    """WP-P7 (the v6b re-pin): A6's view is built on A0's design-A held-out (WP-P4,
    `config/views/v6b-ml-cst2k-dv-encode.toml`), so the figures it inherits from its A0 rung are the
    v6b ones — `data.n_examples`, R19's trunk derived from it, `data.splits_sha256`, the in-loop
    `[eval]` table — all consistent with each other, and each is CHECKED against A6's own view at
    launch (`identity`: A6's trainable count and A6's `splits.json`, A0's database document restricted
    to A6's rows) beside the refusing `view_id` placeholder. Re-pinning A6 moves `view_id`,
    `n_examples` (with its schedule, `test_train_v6_configs.py`) and `splits_sha256` together."""
    from scmd.train.loop import epoch_schedule
    s, r = _spec(a6), _spec(a0)
    if a6 in PINNED:
        # BUILT (2026-11-08): its own count and split, the in-loop table still A0's (refused at design time if a
        # quota exceeds A6's own pool), and R19's trunk re-derived at its own count, below
        assert s.eval_spec == r.eval_spec and (s.n_examples, s.splits_sha256) != (r.n_examples, r.splits_sha256)
        assert (s.n_examples, s.splits_sha256[:16]) == (534139, "781d85095c07033f")
    else:
        assert (s.n_examples, s.splits_sha256, s.eval_spec) == (r.n_examples, r.splits_sha256, r.eval_spec)
    assert s.splits_sha256 and len(s.splits_sha256) == 64
    if s.schedule_shape == "wsd":                        # the pilot trunk (micro-v6 is a one-epoch rung)
        e = epoch_schedule(s.n_examples, s.micro_batch * s.accum_steps)
        assert (s.epochs, s.schedule_total_steps, s.decay_frac, s.ckpt_every_steps) == (e.e3, e.read_3x, e.decay_frac, e.spe)


@pytest.mark.parametrize("a6", [p[0] for p in PAIRS])
def test_the_a6_view_id_placeholder_refuses(a6):
    from scmd.train.v5e import V5eError, check_view_id
    s = _spec(a6)
    if a6 in PINNED:
        # the built view's id (2026-11-08): it matches that view and refuses any other
        assert s.view_id == "a47c185b2d18eb54ef5c9093b8d9d8329558589187a7ad67d142b1b73c9c06ad"
        check_view_id(s.view_id, {"view": {"view_id": s.view_id}}, shard=s.shard)
        with pytest.raises(V5eError):
            check_view_id(s.view_id, {"view": {"view_id": "a" * 64}}, shard=s.shard)
        return
    assert s.view_id == "placeholder:the-a6-dv-view-is-not-built-yet"
    with pytest.raises(V5eError, match="is not a view_id"):
        check_view_id(s.view_id, {"view": {"view_id": "a" * 64}}, shard=s.shard)


# `test_no_host_admits_an_a6_tier_yet` is replaced by `tests/unit/test_v6_placement.py` (WP-P2,
# 2026-10-25), where `pilot40m-v6-dv` is PENDING (its view is not built) and so admitted by no host.


@pytest.mark.measure
def test_a6s_pinned_view_and_count_are_what_identity_and_the_dv_contract_compute_on_a6s_view():
    """The identity check on A6's REAL view (WP-P4): `shard_identity` re-derives the trainable count
    from the view's own splits and refuses any other `n_examples`, and the DV run contract holds (|D|,
    the dynamic tokenizer, R13/R14). A6's view is not built yet, so on a host selecting `measure`
    this ERRORS — the view_id placeholder or the missing shard is a refusal, never a skip (the tier
    contract, `conftest.py`): it turns green only when the integrator's Phase 3 builds the view and
    re-pins `data.view_id` / `data.n_examples` (and the inherited `data.splits_sha256`, A0's v6b
    partition until then — WP-P7) in `pilot40m-v6-dv.toml`."""
    from scmd.common.paths import load_host_config
    from scmd.model.scmd import TIERS

    host = load_host_config()
    spec = _spec("pilot40m-v6-dv")
    ident = R.shard_identity(host, spec)
    assert ident["n_examples"] == spec.n_examples
    got = R.check_shard_vocab_contract(spec, host, TIERS[spec.model_tier])
    assert got["checked"] and got["dv"]
