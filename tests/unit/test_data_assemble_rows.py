"""`assemble_measurements` decides gated-vs-report-only from the GATE, not from the stage name.

The realised tier mixture has been a report-only row since S8, for a reason that was true then:
`[S8.thresholds]` carried no bound for it, and GAP-M2-005's 0.2618 measured a construction (the
near-miss tier asking for 30% of ~60 slots from a bank supplying 1.776 per example) rather than a
sampler. `[S8b]` pre-registers `mixture_realised_maxdev = 0.0041` and gates it.

Both readings have to keep working, because the S8 report is committed evidence and re-derives on
every `scoreboard.py verify`: re-emitting it must still produce a report-only row with no verdict
of its own, and an S8b pass must produce a `pass`/`fail` against the pre-registered bound. Keying
that off `"mixture_realised_maxdev" in gate` rather than off a stage string is what makes it true
for any future block that adds or omits the key.
"""

from __future__ import annotations

import pytest

from scmd.data.cli import assemble_measurements

#: The two blocks' real shapes, reduced to what this row reads. `[S8]` has no mixture bound.
S8_GATE = {"slot_chi2_max": 111.9, "slot_obs_over_exp_maxdev": 0.10, "k_freq_maxdev": 0.0041,
           "dataloader_ex_per_s_min": 707.4}
S8B_GATE = {**S8_GATE, "mixture_realised_maxdev": 0.0041}


#: The pool's realised figures, as `cmd_assemble` records them. Fixed here — the rows they feed are
#: exercised in `test_data_names.py`; what varies below is the mixture.
NAMES = {"n": 65536, "seed": 0, "collisions": 0, "suffixed_frac": 0.0791,
         "underscores_mean": 1.977, "upper_frac": 0.0342, "tokens_mean": 3.08,
         "tokens_max": 8, "widened": 10924}


def _detail(mix: dict[str, float]) -> dict:
    """One synthetic pass. Only `hist['1.0']['tier_mix']` varies between the cases below."""
    hist = {
        "chi2": {"64": 57.0}, "obs_over_exp_maxdev": {"64": 0.05},
        "k_freq_maxdev": 0.003, "k_drawn_maxdev": 0.0003, "n_k_raised": 12,
        "k_freq": {"8": 25}, "k_drawn_freq": {"8": 25}, "tier_mix": mix,
    }
    return {"host": "test", "n_examples": 1000, "n_universe": 10, "seed": 0, "names": NAMES,
            "hist": {"0.0": hist, "1.0": hist}, "epoch37_pure": True,
            "throughput": {"workers": 6, "batch": 64, "multiproc": 900.0,
                           "single_process": 150.0, "n_multiproc": 4000, "why": ""},
            "batch": 64, "hard_k": 24, "n_no_query": 0, "n_no_hard": 0,
            "golden_sha": "0" * 16, "wall_s": 1.0}


def _row(ms: list[dict], key: str) -> dict:
    return next(m for m in ms if m["key"] == key)


#: `gold` is excluded and the rest renormalised, so these are exactly the endpoint.
ON_TARGET = {"gold": 0.05, "random": 0.095, "sibling": 0.2375, "retrieval_hard": 0.6175}
#: `random` over-served by 0.10 — the shape largest-remainder produced at small K.
OFF_TARGET = {"gold": 0.05, "random": 0.19, "sibling": 0.19, "retrieval_hard": 0.57}


def test_the_mixture_row_is_report_only_where_no_bound_was_pre_registered():
    """S8's committed report re-derives, and it must keep re-deriving as report-only."""
    row = _row(assemble_measurements(_detail(OFF_TARGET), S8_GATE), "assemble.tier_mix_maxdev")
    assert row["tol"] == "report-only" and row["target"] == "—"
    assert row["verdict"] == "pass", "a report-only row never fails; it describes"
    assert "carries no `mixture_realised_maxdev`" in row["source"]


@pytest.mark.parametrize("mix,verdict", [(ON_TARGET, "pass"), (OFF_TARGET, "fail")])
def test_the_mixture_row_is_gated_against_the_pre_registered_bound_at_s8b(mix, verdict):
    row = _row(assemble_measurements(_detail(mix), S8B_GATE), "assemble.tier_mix_maxdev")
    assert row["tol"] == "<=" and row["target"] == 0.0041
    assert row["verdict"] == verdict, row["measured"]


def test_the_gated_row_says_what_had_to_change_before_it_could_be_a_bar():
    """A bar that appears without its history reads as a bar that was always met.

    Two things moved: the near-miss tier was withdrawn (so GAP-M2-005's deviation no longer has a
    construction to come from), and the allocator stopped handing its integer remainder to the
    largest fractional part. Neither is inferable from the number.
    """
    src = _row(assemble_measurements(_detail(ON_TARGET), S8B_GATE),
               "assemble.tier_mix_maxdev")["source"]
    assert "WITHDRAWN" in src and "STOCHASTICALLY" in src
    assert "0.0033" in src, "state what the old allocator would have scored against this bound"


# ── the tier's cache depth ───────────────────────────────────────────────────────────────────────

def test_the_hard_negative_cache_must_cover_the_endpoints_demand():
    """`retrieval_hard` draws ONLY from the precomputed BM25 list, so a short list caps the tier.

    THE DEFECT, as a regression. `--hard-k` defaulted to 24, sized when the endpoint asked
    `0.35 x 64 = 23` of the tier. The 3-tier endpoint moves that weight to 0.65, i.e. up to 42 at
    `K_MAX`, and 24 silently capped it: measured on corpus_v2, realised `retrieval_hard` 0.5196
    against a nominal 0.65, `mixture_realised_maxdev` 0.1304 against 0.0041. The shortfall
    redistributed to `sibling` and `random`, so the gate reported a corpus finding for a number
    that was entirely our own provisioning.

    The depth is now DERIVED from the endpoint rather than chosen, which is what makes it survive
    the next reweighting.
    """
    import math

    from scmd.common.schemas import CURRICULUM_END, DISTRACTOR_TIERS, K_MAX

    need = math.ceil(max(CURRICULUM_END) * K_MAX)
    assert need == 42, (CURRICULUM_END, K_MAX)
    assert K_MAX >= need, "the default cache depth must cover the demand it is derived from"
    # And the widest tier is the one the demand is taken from.
    assert DISTRACTOR_TIERS[CURRICULUM_END.index(max(CURRICULUM_END))] == "retrieval_hard"


def test_the_assemble_parser_defaults_the_cache_to_k_max():
    """Asserted on the parser, because the failure was a DEFAULT and defaults are what get used."""
    from scmd.common.schemas import K_MAX
    from scmd.data.cli import build_parser

    args = build_parser().parse_args(["--pure", "assemble", "--stage", "S8b"])
    assert args.hard_k == K_MAX, f"--hard-k defaults to {args.hard_k}, not K_MAX"
