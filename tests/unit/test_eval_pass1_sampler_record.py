"""What drew a pass@1 number, and what it cost — two things the payload has never recorded.

TODAY `pass1_payload` RECORDS THE SEED AND THE DEVICE AND NOTHING ABOUT THE SAMPLER. Two payloads
drawn under different denoise-step counts, different temperatures or different R10 settings are
indistinguishable in the artifact; the only witness is someone's memory of the command line. That was
survivable while exactly one sampler rule existed. It stops being survivable the moment
`--sampler-variant` exists, because then two payloads that differ in the one field the gate compares
look identical on disk.

AND THERE ARE ZERO `torch.cuda` MEMORY CALLS ANYWHERE UNDER `scmd/eval/`. Every peak-VRAM figure in
this project is a *training* step. `CHUNK = 16` was sized to the REPL's `EnvCache` rather than to the
card and its own comment says so, and nothing has ever recorded what the AR arm's 384 sequential
decoder passes cost. This repo's record on unmeasured resources is `configs/main150m.toml` shipping a
micro-batch that OOMs, so the number is taken rather than assumed.

BOTH ARE UNSTAMPED, AND THAT IS THE DESIGN. Recording what drew a number, or what it cost, cannot
change the number — so neither key demotes a gated payload. The three *flags* demote, on their
presence and never on their result, which is the fence `--plumbing` / `--draws` / `--at-step`
already use.
"""

from __future__ import annotations

import importlib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
SRC = (REPO / "scmd" / "eval" / "cli.py").read_text(encoding="utf-8")


def _cli():
    return importlib.import_module("scmd.eval.cli")


def test_the_record_describes_what_was_constructed_not_what_was_asked_for():
    """A record built from `args` describes the request; this must describe the sampler.

    The two differ exactly where a default, a gate threshold or the variant table intervened — which
    is everywhere the question is worth asking.
    """
    from scmd.model.sample import ConfidenceSampler, SamplerConfig
    cli = _cli()
    cfg = SamplerConfig(steps=32, temperature=0.7, schedule_domain="eligible")
    rec = cli._sampler_record(ConfidenceSampler(cfg), type("P", (), {"temperature": 0.7, "n": 8})())
    assert rec["class"] == "ConfidenceSampler"
    assert rec["steps"] == 32
    assert rec["schedule_domain"] == "eligible"
    assert rec["temperature"] == 0.7
    assert rec["is_shipped_default"] is False
    # the knobs that were NOT set are still recorded, at their defaults — an absent knob and a
    # default knob are different facts and the artifact has to distinguish them
    assert rec["pad_draw_policy"] == "commit"
    assert rec["pad_logit_bias"] == 0.0


def test_the_shipped_default_is_recorded_as_such():
    """The gated run's own row: a reader must be able to see that nothing was varied."""
    from scmd.model.sample import ConfidenceSampler, SamplerConfig
    cli = _cli()
    rec = cli._sampler_record(ConfidenceSampler(SamplerConfig(steps=32)),
                              type("P", (), {"temperature": 0.0, "n": 4})())
    assert rec["is_shipped_default"] is True


def test_the_ar_sampler_records_its_own_knobs_and_not_a_shape_it_does_not_have():
    """`ArSampler` is not a `SamplerConfig` holder, and a missing key is information.

    Forcing both samplers through one schema would report `schedule_domain` on an arm that has no
    schedule — which is the exact confusion `resolve_ar` raises to prevent.
    """
    from scmd.model.sample import ArSampler
    cli = _cli()
    rec = cli._sampler_record(ArSampler(), type("P", (), {"temperature": 0.7, "n": 4})())
    assert rec["class"] == "ArSampler"
    assert rec["honour_pad_argmax"] is True
    assert "schedule_domain" not in rec, "the AR arm was given a knob it does not have"
    assert "is_shipped_default" not in rec


def test_the_three_new_flags_demote_on_presence_and_the_two_records_do_not():
    """Asserted on the source: the branch order is the property, and it has no unit-testable seam.

    `demoted_because` names WHICH flag demoted the payload, so a reader does not have to diff two
    command lines to find out — the failure `--plumbing` alone has, since it says only *that*
    something was varied.
    """
    assert 'payload["demoted_because"] = demoted' in SRC
    assert 'payload["plumbing_check"] = True' in SRC
    for flag in ("sampler_variant=", "temperature=", "draw_seed="):
        assert flag in SRC, f"{flag} does not appear in demoted_because"
    # and the two records sit OUTSIDE that block
    i_demote = SRC.index('payload["demoted_because"] = demoted')
    for key in ('payload["sampler"] = _sampler_record', 'payload["peak_vram_gb"]'):
        assert SRC.index(key) > i_demote, f"{key} is inside the demotion block"


def test_the_variant_is_quoted_by_name_from_the_one_table_both_stages_read():
    """Re-typing the winner's config here would let Stage 1 and Stage 2 mean different rules."""
    assert "from scmd.eval.variants import resolve, resolve_ar" in SRC
    assert "resolve_ar(args.sampler_variant" in SRC


def test_peak_memory_is_reset_before_the_chunk_loop_and_read_after_it():
    """Read without a reset, `max_memory_allocated` reports the high-water mark of model LOADING."""
    i_reset = SRC.index("reset_peak_memory_stats")
    i_loop = SRC.index("for lo in range(0, len(rows), CHUNK)")
    i_read = SRC.index("max_memory_allocated")
    assert i_reset < i_loop < i_read


@pytest.mark.parametrize("variant", ["C1_quota_over_eligible", "A1_greedy_on_pad_draw"])
def test_every_variant_the_screen_can_shortlist_resolves_into_a_real_sampler(variant):
    """A name the screen promotes must construct here, or Stage 2 fails after the GPU is spent."""
    from scmd.eval.variants import resolve
    from scmd.model.sample import ConfidenceSampler
    s = ConfidenceSampler(resolve(variant, steps=32, temperature=0.7))
    rec = _cli()._sampler_record(s, type("P", (), {"temperature": 0.7, "n": 8})())
    assert rec["is_shipped_default"] is False, f"{variant} resolved to the shipped default"
