"""`tools/measure/gold_path.py`'s guard against becoming a curve for a sampler nobody runs.

THE THIRD-FORK PROBLEM, AND WHY IT NEEDS A TEST RATHER THAN A COMMENT
────────────────────────────────────────────────────────────────────
`ConfidenceSampler.sample` is one implementation of §6's step kernel. `gold_path.rollout` is a
second, deliberately: its exactness argument needs the eligible set and the two commit branches
written out rather than called, because the whole claim is that `take` is a function of the state
alone and therefore the same for every temperature. `tools/measure/demask_fix_probe.py` was a THIRD,
and it is the cautionary case — by the time it was deleted, two of its four "variants" had silently
become the shipped baseline, and nothing anywhere failed. A fork does not announce that the original
moved underneath it.

So `_supported` refuses any `SamplerConfig` whose rule the replay does not implement, and this file
pins that refusal against the actual field list rather than against a hand-maintained copy of it. A
knob added to `SamplerConfig` tomorrow is either added to `_MODELLED` — which is a claim that
`rollout` implements it, and the author has to look — or it makes this test go red. Silence is the
one outcome that is not available.

WHY THE MODELLED SET IS SMALL, AND WHY `pad_logit_bias` IS IN IT
───────────────────────────────────────────────────────────────
`pad_draw_policy`, `top_p`/`top_k`, `schedule_domain`, `max_take_per_step`, `conf_threshold` and
`guidance_scale` each change which positions are taken or what is committed at them, and none is
implemented in the replay. `pad_logit_bias` is different in kind: it is added to the logits before
any softmax, so it moves exactly the tensor the replay already reads, and modelling it costs one
line. That is why family D can be priced analytically from one rollout and families C and E cannot.
"""

from __future__ import annotations

import dataclasses
import importlib.util
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

from scmd.model.sample import SamplerConfig  # noqa: E402

REPO = Path(__file__).resolve().parent.parent.parent


def _gold_path():
    """Import the tool by path — `tools/` is not a package and must not become one for a test."""
    spec = importlib.util.spec_from_file_location(
        "_gold_path_under_test", REPO / "tools" / "measure" / "gold_path.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_the_shipped_config_is_supported_and_the_modelled_set_is_a_subset_of_the_real_fields():
    """The baseline must pass, and `_MODELLED` must not name a field that no longer exists.

    A stale entry is the quiet direction of this failure: `_supported` compares against fields it
    reads off the dataclass, so a `_MODELLED` name that has been renamed away would simply never
    match anything and would silently widen what the tool accepts.
    """
    gp = _gold_path()
    gp._supported(SamplerConfig())
    fields = {f.name for f in dataclasses.fields(SamplerConfig)}
    assert fields >= gp._MODELLED, f"_MODELLED names fields that do not exist: {gp._MODELLED - fields}"


@pytest.mark.parametrize("kwargs", [
    {"pad_draw_policy": "greedy"},
    {"pad_draw_policy": "remask"},
    {"top_p": 0.9},
    {"top_k": 50},
    {"schedule_domain": "eligible"},
    {"max_take_per_step": 4},
    {"conf_threshold": 0.5},
    {"guidance_scale": 2.0},
    {"ptr_first": True},
    {"ptr_temperature": 1.5, "temperature": 0.7},
    {"ptr_slots_min": 2},
])
def test_every_unmodelled_knob_is_refused_by_name(kwargs):
    """Refused, and the message says which knob — a `SystemExit` with no name is a puzzle at 3am."""
    gp = _gold_path()
    with pytest.raises(SystemExit, match=next(iter(kwargs))):
        gp._supported(SamplerConfig(**kwargs))


def test_the_one_knob_the_replay_does_implement_is_accepted():
    """`pad_logit_bias` acts before the softmax, so the replay reads the tensor it already read.

    This is what makes family D priceable from one rollout: the eligible set still does not move
    with the temperature, so the whole `DEFAULT_TEMPS` grid still comes out of a single sweep.
    """
    _gold_path()._supported(SamplerConfig(pad_logit_bias=-1.0))


@pytest.mark.parametrize("kwargs", [{"early_exit": True}, {"compact": True}, {"shared_memory": True}])
def test_the_x064_cost_knobs_are_modelled_as_no_ops(kwargs):
    """X-064's three cost knobs leave the per-row distribution alone (decided beside `_MODELLED`),
    so a curve under one is accepted — at the default temperature 0, the only regime in which they
    do not also need the refused `max_take_per_step == 1`."""
    _gold_path()._supported(SamplerConfig(**kwargs))


def test_a_new_sampler_knob_cannot_be_added_without_someone_deciding_about_this_tool():
    """The durable half. This is the test that goes red when `SamplerConfig` grows a field.

    Whoever adds it must then either implement it in `rollout` and list it in `_MODELLED`, or leave
    it out and accept that curves under it are refused. Both are fine; not noticing is not.
    """
    gp = _gold_path()
    known = {f.name for f in dataclasses.fields(SamplerConfig)}
    # `seq_prefix_frac` (family E, 2026-08-22): DECIDED — left unmodelled. The sequential prefix
    # changes which positions are masked at every step of the replay, so modelling it means
    # re-deriving the whole eligible-set recursion; until someone needs an exact P(gold | T) under
    # an E variant, a curve requested under one is REFUSED by `_supported`, which is this guard's
    # own second branch.
    # `seq_prefix_order` (E3/E4, same day): unmodelled with it — the order only acts when the
    # frac is nonzero, and a non-default value alone is refused by the same comparison.
    # `eos_mode` / `eos_id` (family G, P17, 2026-09-16): DECIDED — left unmodelled. The terminator
    # modes rewrite the pad logit and force the tail as a function of committed `<eos>`, which the
    # replay's eligible-set recursion does not carry; they only apply to eos-trained checkpoints,
    # none of which exists yet. A curve under a non-default `eos_mode` is REFUSED by `_supported`.
    # `early_exit` / `compact` / `shared_memory` (X-064, decided 2026-10-20 by WP-J): MODELLED as
    # no-ops — an exact shortcut, a per-row skip of finished rows, and the same decoder function
    # through another kernel schedule; none changes the per-row distribution `rollout` prices (the
    # reasons are beside `_MODELLED`). Their `temperature > 0` regime needs `max_take_per_step == 1`,
    # which stays refused.
    # `ptr_first` / `ptr_temperature` / `ptr_slots_min` (WP-J, X-087 (iv), 2026-10-20): DECIDED —
    # left unmodelled. Each changes the take or the draw on the pointer block, so a curve under one
    # is REFUSED by `_supported`.
    # `abort_after_step` (perf/draw-speed, 2026-11-02): DECIDED — left unmodelled. The cap censors
    # rows not done by step P, which turns `P(gold | T)` into `P(gold done by P | T)`; a curve under a
    # non-zero cap is REFUSED by `_supported` (it also needs `early_exit`'s `max_take_per_step == 1`
    # regime at `temperature > 0`, refused there already).
    expected = {"steps", "exclude_pad_from_ranking", "temperature", "pad_id", "mask_id",
                "pad_draw_policy", "top_p", "top_k", "pad_logit_bias", "schedule_domain",
                "max_take_per_step", "conf_threshold", "guidance_scale", "seq_prefix_frac",
                "seq_prefix_order", "eos_mode", "eos_id", "early_exit", "compact", "shared_memory",
                "ptr_first", "ptr_temperature", "ptr_slots_min", "abort_after_step"}
    assert known == expected, (
        f"SamplerConfig's fields changed: {sorted(known ^ expected)}. Decide what "
        "`tools/measure/gold_path.py` does about it — implement the knob in `rollout` and add it to "
        "`_MODELLED`, or leave it unmodelled so a curve under it is refused — then update this set.")
    assert known > gp._MODELLED, "every field is modelled; the guard can no longer refuse anything"
