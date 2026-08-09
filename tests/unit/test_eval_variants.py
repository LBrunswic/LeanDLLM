"""`scmd.eval.variants` against the pre-registration it implements.

THE FAILURE THIS FILE EXISTS TO PREVENT
───────────────────────────────────────
A screen chooses a shortlist from a Lean-free table; a Lean-verified stage then scores the winner.
If those two stages resolved a variant name independently, the cheap stage could screen one rule and
the expensive stage confirm another, and nothing in either artifact would show it — both would say
`"sampler_variant": "A1_greedy_on_pad_draw"`. `resolve()` is the single definition and this file is
what keeps it tied to `tests/fixtures/sampler_screen_prereg.json`, so a fourteenth row cannot appear
once the thirteen have numbers.

The second failure, and it is the quieter one: a variant with no analogue on the AR arm silently
scored as the baseline there. That run succeeds, produces a plausible number, and compares a tuned
decoder against an untuned one while the artifact records both as the same variant. `resolve_ar`
refuses instead, and `plan/P8-gate/sampler-screen.md` §7 requires the resulting tuning asymmetry in
a headline rather than a footnote.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

from scmd.eval.variants import (  # noqa: E402
    VARIANTS,
    VariantError,
    arm_variants,
    needs_batch_uncond,
    resolve,
    resolve_ar,
    sampler_for,
)
from scmd.model.sample import ArSampler, ConfidenceSampler, SamplerConfig  # noqa: E402

REPO = Path(__file__).resolve().parent.parent.parent
PREREG = json.loads(
    (REPO / "tests" / "fixtures" / "sampler_screen_prereg.json").read_text(encoding="utf-8"))


def test_the_table_is_exactly_the_pre_registered_one():
    """Neither more nor fewer rows, and the same names. A variant added after the fact is WR-20."""
    assert set(VARIANTS) == set(PREREG["variants"]), (
        f"table and pre-registration disagree: only in code "
        f"{sorted(set(VARIANTS) - set(PREREG['variants']))}, only in fixture "
        f"{sorted(set(PREREG['variants']) - set(VARIANTS))}")


def test_the_arms_column_matches_the_pre_registration_in_both_directions():
    """`ar: None` in the table and `arms: ["scmd"]` in the fixture must mean the same thing.

    Checked both ways round on purpose: a variant the fixture promises on the AR arm and the code
    refuses would fail a queue job at 3am, and a variant the code allows and the fixture does not
    promise would quietly widen the campaign.
    """
    for name, spec in VARIANTS.items():
        declared = set(PREREG["variants"][name]["arms"])
        implemented = {"scmd"} | ({"ar"} if spec.get("ar") is not None else set())
        assert declared == implemented, (
            f"{name}: pre-registered for {sorted(declared)}, implemented for {sorted(implemented)}")
        if spec.get("ar") is None:
            assert "no_ar_analogue" in PREREG["variants"][name], (
                f"{name} has no AR analogue and the fixture does not say WHY. That reason is what "
                "§7 turns into a disclosed tuning asymmetry rather than an unexplained gap.")
    assert set(arm_variants("scmd")) == set(VARIANTS)
    assert "A2_remask_on_pad_draw" not in arm_variants("ar")
    assert not any(k.startswith("C") for k in arm_variants("ar"))


def test_the_baseline_resolves_to_the_shipped_sampler_and_nothing_else_does():
    """The null variant's whole job: `--sampler-variant baseline` must change nothing.

    Stage 2's strongest control is a run under this name reproducing the committed payload bit for
    bit, and that control is only meaningful if `baseline` is provably the shipped configuration
    rather than a configuration that currently happens to agree with it.
    """
    cfg = resolve("baseline", steps=32, temperature=0.7)
    assert cfg.is_shipped_default
    assert cfg == SamplerConfig(steps=32, temperature=0.7)
    others = [n for n in VARIANTS if n != "baseline"]
    for name in others:
        got = resolve(name, steps=32, temperature=0.7, ly=384)
        assert not got.is_shipped_default, f"{name} resolves to the shipped sampler — a duplicate row"


def test_every_variant_resolves_and_carries_the_runs_steps_and_temperature_rather_than_its_own():
    """`steps` and `temperature` belong to the RUN, not to the variant.

    `[S17.thresholds].denoise_steps` pins the first and `EvalProtocol` the second; a table holding
    its own copies would be a second place for either to drift from, and the drift would show up as
    a variant that was quietly screened at a different temperature than it was scored at.
    """
    for name in VARIANTS:
        cfg = resolve(name, steps=17, temperature=0.42, ly=384)
        assert cfg.steps == 17 and cfg.temperature == 0.42, name


def test_the_derived_cap_is_computed_from_the_geometry_and_refuses_to_guess_it():
    """`C2`'s cap is `⌈ly/steps⌉`, which is not knowable until a batch exists."""
    assert resolve("C2_cap_per_step", steps=32, temperature=0.7, ly=384).max_take_per_step == 12
    assert resolve("C2_cap_per_step", steps=32, temperature=0.7, ly=96).max_take_per_step == 3
    with pytest.raises(VariantError, match="block length"):
        resolve("C2_cap_per_step", steps=32, temperature=0.7)


def test_a_variant_with_no_ar_analogue_is_refused_rather_than_silently_run_as_the_baseline():
    """The quiet failure: a successful run, a plausible number, and an unmatched comparison."""
    for name in ("A2_remask_on_pad_draw", "C1_quota_over_eligible", "C3b_conf_thresh_90"):
        with pytest.raises(VariantError, match="no AR analogue"):
            resolve_ar(name, temperature=0.7)
    assert resolve_ar("A1_greedy_on_pad_draw", temperature=0.7)["pad_draw_policy"] == "greedy"
    assert resolve_ar("D1a_pad_bias_1", temperature=0.7)["pad_logit_bias"] == -1.0


def test_an_unknown_name_names_the_pre_registration_rather_than_falling_back():
    """A typoed `--sampler-variant` must not measure the baseline under someone else's label."""
    with pytest.raises(VariantError, match="sampler-screen"):
        resolve("A1_greedy_on_pad_drawww", steps=32, temperature=0.7)
    with pytest.raises(VariantError, match="unknown sampler variant"):
        resolve_ar("nope", temperature=0.7)


def test_sampler_for_builds_the_right_class_per_arm():
    """A driver must never assemble a sampler from a config it half-understands."""
    assert isinstance(sampler_for("B2_topp95", "scmd", steps=32, temperature=0.7),
                      ConfidenceSampler)
    ar = sampler_for("B2_topp95", "ar", steps=32, temperature=0.7)
    assert isinstance(ar, ArSampler) and ar.top_p == 0.95 and ar.temperature == 0.7


def test_the_guidance_variant_declares_that_it_needs_a_caller_built_unconditional_batch():
    """`ConfidenceSampler.sample` refuses without one, so a driver has to know in advance.

    Discovering it from an exception two hours into a queue is the difference between a job that
    fails at minute zero and one that fails after the GPU lock has been held all evening.
    """
    assert needs_batch_uncond("D2_cfg_base_dropped")
    assert not any(needs_batch_uncond(n) for n in VARIANTS if n != "D2_cfg_base_dropped")


def test_the_anchor_is_the_only_shortlist_ineligible_row_and_it_is_greedy():
    """`top_k = 1` is greedy: perfect on every splice statistic, worthless as a prover."""
    ineligible = [n for n, v in PREREG["variants"].items() if not v["shortlist_eligible"]]
    assert ineligible == ["B_anchor_topk1"]
    assert resolve("B_anchor_topk1", steps=32, temperature=0.7).top_k == 1
