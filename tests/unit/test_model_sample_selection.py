"""`_topk_mask` and `_quota` — direct corner-case pins for the two selection primitives.

Both are load-bearing for R10 (the `& isfinite` tail of `_topk_mask` is what keeps a `-inf`'d
pad-argmax position from ever being taken) and for `gold_path.py`'s exactness argument (which
CALLS them precisely because argsort's tie-break is unspecified and fp32 confidence saturates at
1.0). Until 2026-08-07 neither had a direct unit test — the audit's G7 finding — so a regression
in either would have surfaced only as a wrong trajectory somewhere downstream. Corner cases here,
trajectory semantics in `test_model_sample.py`.
"""

from __future__ import annotations

import math

import pytest

torch = pytest.importorskip("torch")

from scmd.model.sample import ConfidenceSampler, SamplerConfig, _topk_mask  # noqa: E402

INF = float("inf")


def _t(rows):
    return torch.tensor(rows, dtype=torch.float32)


def test_a_quota_beyond_the_finite_count_takes_only_the_finite_ones():
    """R10's guarantee lives here: `-inf` never wins, however large the quota grows.

    This is the exact line (`& torch.isfinite(scores)`) that makes the final-step fallback
    reachable ROUTINELY — a rankable row at `step == steps` gets `quota = remaining`, and its
    pad-argmax positions are STILL refused, falling through to the argmax-commit block.
    """
    scores = _t([[0.9, -INF, 0.3, -INF]])
    take = _topk_mask(scores, torch.tensor([4]))
    assert take.tolist() == [[True, False, True, False]]


def test_a_row_with_nothing_finite_takes_nothing_at_any_quota():
    scores = _t([[-INF, -INF, -INF]])
    for q in (0, 1, 3, 99):
        assert _topk_mask(scores, torch.tensor([q])).sum() == 0


def test_a_zero_or_negative_quota_takes_nothing():
    scores = _t([[0.9, 0.8, 0.7]])
    assert _topk_mask(scores, torch.tensor([0])).sum() == 0
    assert _topk_mask(scores, torch.tensor([-3])).sum() == 0


def test_tied_scores_take_exactly_the_quota_and_only_finite_positions():
    """fp32 confidence saturates at exactly 1.0 for any runner-up below 2^-24, so whole tails tie.

    WHICH of the tied positions wins is `argsort`'s unspecified tie-break and is deliberately NOT
    pinned — `gold_path.py` refuses to reimplement the selection for exactly that reason. What is
    pinned: the count is exact and no `-inf` sneaks in through a tie.
    """
    scores = _t([[1.0, 1.0, 1.0, 1.0, -INF]])
    take = _topk_mask(scores, torch.tensor([2]))
    assert int(take.sum()) == 2
    assert not take[0, 4]


def test_per_row_quotas_are_independent():
    scores = _t([[0.9, 0.8, 0.7], [0.9, 0.8, 0.7]])
    take = _topk_mask(scores, torch.tensor([1, 3]))
    assert int(take[0].sum()) == 1 and int(take[1].sum()) == 3


def _quotas(steps: int, n0: int) -> list[int]:
    s = ConfidenceSampler(SamplerConfig(steps=steps))
    remaining = torch.tensor([n0])
    out = []
    for step in range(1, steps + 1):
        q = s._quota(remaining, torch.tensor([n0]), step)
        out.append(int(q))
        remaining = remaining - q
    return out


@pytest.mark.parametrize("steps,n0", [(32, 384), (32, 11), (4, 3), (8, 1), (32, 1)])
def test_the_quota_schedule_terminates_in_exactly_steps_and_never_overdraws(steps, n0):
    """`target = n0·(1 − step/steps)` rounded: the loop must finish at `steps` whatever the mix.

    Two corner properties the docstring promises and nothing pinned: at least ONE position per
    step while anything remains (a zero-rounding quota would silently lengthen the schedule), and
    the cumulative take is exactly `n0` at the last step — median gold proofs are 11 tokens in a
    384-position block, so the tiny-`n0` rows are the common case, not the corner.
    """
    qs = _quotas(steps, n0)
    assert sum(qs) == n0
    assert all(q >= 1 for q in qs[:min(n0, steps)])
    assert all(q >= 0 for q in qs)


def test_a_quota_on_an_exhausted_row_is_zero_not_one():
    """The `min=1` floor applies only while something remains — `where(remaining > 0, ...)`."""
    s = ConfidenceSampler(SamplerConfig(steps=8))
    q = s._quota(torch.tensor([0]), torch.tensor([5]), 3)
    assert int(q) == 0


def test_the_quota_never_exceeds_remaining():
    s = ConfidenceSampler(SamplerConfig(steps=4))
    for step in (1, 2, 3, 4):
        for rem in (1, 2, 7):
            q = s._quota(torch.tensor([rem]), torch.tensor([7]), step)
            assert 0 <= int(q) <= rem, (step, rem, int(q))


def test_confidence_ties_at_saturation_do_not_change_the_take_count():
    """A whole saturated tail plus one sharper position: count stays exact under fp32 equality."""
    conf = _t([[1.0] * 6 + [0.5]])
    take = _topk_mask(conf, torch.tensor([3]))
    assert int(take.sum()) == 3
    assert not take[0, 6], "0.5 must lose to six saturated 1.0s at quota 3"
    assert math.isfinite(float(conf.max()))
