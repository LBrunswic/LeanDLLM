"""The mitigation knobs `plan/P8-gate/sampler-screen.md` pre-registered, one test per knob.

WHAT THIS FILE IS FOR, AND WHY THE FIRST TEST IS THE IMPORTANT ONE
─────────────────────────────────────────────────────────────────
`SamplerConfig` grew eight fields so that a variant is a CONFIGURATION rather than a copied loop.
`tools/measure/demask_fix_probe.py` was the copied loop, and by the time it was deleted two of its
four variants had silently become the shipped baseline — a fork of a 100-line step kernel does not
announce that the original moved underneath it.

The whole campaign rests on those eight fields being inert at their defaults, because `[S10]`'s
overfit fixture, `[S11]`'s bitwise resume and every committed temperature row were measured before
they existed. Two of them are inert for a stronger reason than "the branch is skipped", and that
reason is worth stating because it is what makes the null-variant control meaningful: **at
`temperature == 0` the draw IS the argmax**, so `pad_draw_policy`'s three values cannot be told
apart and `top_p`/`top_k` have nothing to truncate. An inertness claim that held only by
control-flow would be one refactor away from being false.

WHAT EACH KNOB IS FOR, IN ONE LINE EACH
───────────────────────────────────────
  * `pad_draw_policy` — GAP-M3-005's two candidate repairs, plus today's behaviour as a named value.
  * `top_p` / `top_k` — the same defect PREVENTED rather than repaired: once `<pad>` is outside the
    nucleus at a content position it cannot be drawn at any seed, which is a stronger statement than
    any policy makes.
  * `pad_logit_bias` — the only knob that can reach a target `gold_path.py` calls unreachable at
    every temperature, because it moves `greedy` and R10 keys on `greedy`.
  * `schedule_domain` / `max_take_per_step` / `conf_threshold` — whether the confidence ordering
    ever binds at all. `Sampled.quota_bound_steps == 0` is the measurement that says it did not.
  * `guidance_scale` — classifier-free guidance against a caller-supplied unconditional batch.
"""

from __future__ import annotations

import math

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import PAD_ID  # noqa: E402
from scmd.model.sample import (  # noqa: E402
    ArSampler,
    ConfidenceSampler,
    SampleError,
    SamplerConfig,
    _bias_pad,
    _truncate,
)
from tests.unit.test_model_sample_temperature import (  # noqa: E402
    LY,
    PLEN,
    K,
    KnowsTheAnswerAndTheLength,
    KnowsTheAnswerButDoubtsIt,
    KnowsTheAnswerButDoubtsItCausal,
    V,
    _batch,
    _pad_deletions,
)

SEEDS = range(6)


def _run(model, cfg: SamplerConfig, seed: int, *, trace: bool = False):
    return ConfidenceSampler(cfg).sample(model, _batch(),
                                         generator=torch.Generator().manual_seed(seed), trace=trace)


# ══ inertness ════════════════════════════════════════════════════════════════════════════════════
def test_every_new_knob_defaults_to_the_value_that_reproduces_the_shipped_sampler():
    """The defaults, asserted as VALUES rather than trusted as behaviour.

    A test that only checked trajectories would pass if a default changed and the two stubs here
    happened not to notice. This pins the surface itself, which is what the screen's `baseline`
    variant and `is_shipped_default` both mean when they say "the shipped sampler".
    """
    cfg = SamplerConfig()
    assert cfg.pad_draw_policy == "commit"
    assert cfg.top_p is None and cfg.top_k == 0
    assert cfg.pad_logit_bias == 0.0
    assert cfg.schedule_domain == "block"
    assert cfg.max_take_per_step == 0
    assert cfg.conf_threshold is None
    assert cfg.guidance_scale == 1.0
    assert cfg.is_shipped_default
    # and the two that predate the campaign, so a later edit cannot quietly move them either
    assert cfg.temperature == 0.0 and cfg.exclude_pad_from_ranking is True


@pytest.mark.parametrize("temperature", [0.0, 0.7])
@pytest.mark.parametrize("model_cls", [KnowsTheAnswerAndTheLength, KnowsTheAnswerButDoubtsIt])
def test_spelling_the_defaults_out_is_bitwise_identical_to_not_passing_them(model_cls, temperature):
    """`SamplerConfig()` and `SamplerConfig(<every default typed>)` must be the same trajectory.

    This is the closest a test can get to "the commit that added these fields changed nothing",
    short of pickling a pre-change trajectory — and it catches the failure that actually happens,
    which is a branch whose "off" value is subtly not off (`guidance_scale = 1.0` computing
    `u + 1.0*(c-u)` is arithmetically the identity and is NOT bitwise it).
    """
    explicit = SamplerConfig(steps=32, temperature=temperature, pad_draw_policy="commit",
                             top_p=None, top_k=0, pad_logit_bias=0.0, schedule_domain="block",
                             max_take_per_step=0, conf_threshold=None, guidance_scale=1.0)
    default = SamplerConfig(steps=32, temperature=temperature)
    for seed in SEEDS:
        assert torch.equal(_run(model_cls(), explicit, seed).y, _run(model_cls(), default, seed).y)


def test_the_three_pad_draw_policies_are_indistinguishable_under_greedy_decoding():
    """The inertness argument that is about arithmetic rather than about control flow.

    At `temperature == 0` the sampler never calls `_categorical`, so `pred is greedy` and the set
    `pred == pad & greedy != pad` is EMPTY. All three policies therefore agree bitwise, which is
    why `[S10]`'s overfit fixture and `[S11]`'s bitwise resume cannot move when the default flips.
    """
    base = _run(KnowsTheAnswerButDoubtsIt(), SamplerConfig(steps=32, temperature=0.0), 0)
    for policy in ("greedy", "remask"):
        out = _run(KnowsTheAnswerButDoubtsIt(),
                   SamplerConfig(steps=32, temperature=0.0, pad_draw_policy=policy), 0)
        assert torch.equal(out.y, base.y), f"{policy} moved a greedy trajectory"
        assert out.pad_against_argmax == base.pad_against_argmax == 0


# ══ F1 — pad_draw_policy ═════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("policy", ["greedy", "remask"])
def test_both_pad_draw_repairs_stop_the_drawn_pad_from_reaching_the_proof_body(policy):
    """GAP-M3-005's two candidates, against the stub whose `xfail(strict)` twin pins the defect.

    `_pad_deletions` counts committed `<pad>` inside `[0, PLEN)` — every one of them a token
    `render_proof` deletes without trace, turning one proof into two spliced fragments.
    """
    for seed in SEEDS:
        out = _run(KnowsTheAnswerButDoubtsIt(),
                   SamplerConfig(steps=32, temperature=0.7, pad_draw_policy=policy), seed)
        assert _pad_deletions(out.y[0]) == 0, f"{policy} seed {seed} still spliced"
        assert out.pad_against_argmax == 0, f"{policy} seed {seed} committed pad against an argmax"


def test_the_shipped_policy_still_exhibits_the_defect_so_the_repair_is_measured_not_assumed():
    """A repair whose control never fails is a repair that was never needed.

    Over these seeds the shipped `"commit"` policy must splice at least once — otherwise the two
    tests above prove nothing about this stub and the whole comparison is vacuous.
    """
    spliced = sum(_pad_deletions(_run(KnowsTheAnswerButDoubtsIt(),
                                      SamplerConfig(steps=32, temperature=0.7), s).y[0])
                  for s in SEEDS)
    assert spliced > 0, "the control did not splice; this stub can no longer see GAP-M3-005"


def test_remask_returns_a_fully_resolved_proof_and_says_how_many_it_deferred():
    """Withdrawing a position from `take` must not leave a `<mask>` behind.

    The loop is bounded by `steps`, so a policy that defers indefinitely would return a proof
    nothing downstream can render or verify. The post-loop fill is what catches it, and `remasked`
    is what says the branch fired at all rather than being dead code that happens to be safe.
    """
    seen = 0
    for seed in SEEDS:
        out = _run(KnowsTheAnswerButDoubtsIt(),
                   SamplerConfig(steps=32, temperature=0.7, pad_draw_policy="remask"), seed)
        assert not bool((out.y == SamplerConfig().mask_id).any())
        seen += out.remasked
    assert seen > 0, "`remask` never withdrew a position — the test proves nothing"


# ══ F1 by construction — truncation ══════════════════════════════════════════════════════════════
def test_a_nucleus_that_excludes_pad_makes_the_splice_unreachable_at_every_seed():
    """The difference between repairing a draw and never being able to draw it.

    At a content position the stub puts 0.40 on `<pad>` and 0.60 on gold; tempered at 0.7 that is
    ~0.36 against ~0.64, so a nucleus of 0.55 admits gold alone. No policy is consulted, no counter
    increments — `<pad>` is simply not in the support.
    """
    for seed in SEEDS:
        out = _run(KnowsTheAnswerButDoubtsIt(),
                   SamplerConfig(steps=32, temperature=0.7, top_p=0.55), seed)
        assert _pad_deletions(out.y[0]) == 0, f"top_p=0.55 seed {seed} still drew <pad>"
    # and the control: a nucleus wide enough to keep `<pad>` still reaches the defect
    wide = sum(_pad_deletions(_run(KnowsTheAnswerButDoubtsIt(),
                                   SamplerConfig(steps=32, temperature=0.7, top_p=0.95), s).y[0])
               for s in SEEDS)
    assert wide > 0, "top_p=0.95 excluded <pad> too — the 0.55 result is not about the nucleus"


def test_top_k_one_reproduces_the_greedy_trajectory_exactly():
    """The knob's own degenerate setting, used as a check on the knob.

    `top_k = 1` leaves one id in the support, so the multinomial is a no-op and the trajectory must
    equal `temperature = 0`'s. It is also the reason `distinct_frac` is a pre-registered promotion
    criterion: this configuration scores perfectly on every splice statistic and proves nothing.
    """
    greedy = _run(KnowsTheAnswerButDoubtsIt(), SamplerConfig(steps=32, temperature=0.0), 0).y
    for seed in SEEDS:
        out = _run(KnowsTheAnswerButDoubtsIt(),
                   SamplerConfig(steps=32, temperature=0.7, top_k=1), seed)
        assert torch.equal(out.y, greedy), f"top_k=1 seed {seed} is not greedy"


def test_truncate_always_keeps_rank_zero_however_small_top_p_is():
    """The property both claims above rest on, tested on the helper rather than through a sampler.

    `cumsum - probs` is the mass strictly BEFORE each element, which is 0 for the argmax and
    therefore below every legal `top_p`. Written the obvious way — `cumsum <= p` — a distribution
    whose argmax already exceeds `p` would have an empty support and `multinomial` would raise.
    """
    logits = torch.tensor([[[3.0, 1.0, 0.5, -2.0]]])
    for p in (1e-6, 0.1, 0.5, 0.9999, 1.0):
        out = _truncate(logits, top_k=0, top_p=p)
        assert torch.isfinite(out[0, 0, 0]), f"top_p={p} dropped the argmax"
        assert int(torch.isfinite(out).sum()) >= 1
    # top_k=1 is exactly the argmax, and a k past the vocabulary is a no-op rather than an error
    assert int(torch.isfinite(_truncate(logits, top_k=1, top_p=None)).sum()) == 1
    assert torch.equal(_truncate(logits, top_k=99, top_p=None), logits)


# ══ F3 — pad_logit_bias ══════════════════════════════════════════════════════════════════════════
def test_a_negative_pad_bias_takes_argmaxes_away_from_pad_and_therefore_moves_r10():
    """F3's lever has to move `greedy`, because R10 keys on `greedy` and nothing else.

    A bias applied only to the DRAW would leave every position R10 excludes exactly as excluded as
    it was, so the tail would stay unreachable at every temperature — which is the situation
    `pass1_r10_reachability_report_only` was pre-registered to measure.
    """
    tail_conf = math.log(0.987385) - math.log((1.0 - 0.987385) / 4)   # pad's margin at the tail
    mild = _run(KnowsTheAnswerAndTheLength(),
                SamplerConfig(steps=32, temperature=0.0, pad_logit_bias=-(tail_conf / 2)), 0)
    hard = _run(KnowsTheAnswerAndTheLength(),
                SamplerConfig(steps=32, temperature=0.0, pad_logit_bias=-(tail_conf * 2)), 0)
    base = _run(KnowsTheAnswerAndTheLength(), SamplerConfig(steps=32, temperature=0.0), 0)
    assert int((base.y[0, PLEN:] != PAD_ID).sum()) == 0, "the control's tail is not all <pad>"
    assert int((mild.y[0, PLEN:] != PAD_ID).sum()) == 0, "a bias inside the margin moved the tail"
    assert int((hard.y[0, PLEN:] != PAD_ID).sum()) > 0, "a bias past the margin did not move it"
    assert torch.equal(hard.y[0, :PLEN], base.y[0, :PLEN]), "the proof body moved too"


def test_the_pad_bias_touches_masked_positions_only_and_never_mutates_its_input():
    """Two failures that would both read as a wrong number rather than as an exception.

    `Tensor.float()` on an fp32 tensor returns SELF, so an in-place write here would corrupt the
    `constrained` tensor the post-loop fill reuses. And biasing a RESOLVED position would fight
    `carry_over_unmask`'s one-hot, which §6 states as part of the reverse process rather than as an
    implementation detail.
    """
    logits = torch.zeros(1, 3, 5)
    original = logits.clone()
    masked = torch.tensor([[True, False, True]])
    out = _bias_pad(logits, masked, -2.0, pad_id=PAD_ID)
    assert torch.equal(logits, original), "_bias_pad wrote through its input"
    assert out[0, 0, PAD_ID] == -2.0 and out[0, 2, PAD_ID] == -2.0
    assert out[0, 1, PAD_ID] == 0.0, "an unmasked position was biased"
    assert torch.equal(_bias_pad(logits, masked, 0.0, pad_id=PAD_ID), original)


# ══ F2 — does the confidence ordering ever bind? ═════════════════════════════════════════════════
def test_the_block_schedule_can_take_a_whole_eligible_set_at_once_and_the_eligible_one_cannot():
    """F2, as the difference between two schedules on the same stub.

    The shipped `_quota` is linear in `n0`, the whole `Ly` block — which the model wants `<pad>` at
    almost everywhere — so it opens at `n0/steps` while the set of positions R10 permits is far
    smaller. When the quota exceeds that set, `take` IS the set: every eligible position is
    finalised in the same step, in parallel, and 32 steps buy what one would. `quota_bound_steps`
    counts the (example, step) pairs where the ordering actually had to choose.
    """
    cfg_block = SamplerConfig(steps=32, temperature=0.0)
    cfg_elig = SamplerConfig(steps=32, temperature=0.0, schedule_domain="eligible")
    block = _run(KnowsTheAnswerAndTheLength(), cfg_block, 0, trace=True)
    elig = _run(KnowsTheAnswerAndTheLength(), cfg_elig, 0, trace=True)
    # PLEN = 6 content positions are eligible at step 1; the block quota is `n0 - round(n0*31/32)`.
    assert block.trace[0].eligible[0] == PLEN
    assert elig.trace[0].taken[0] < block.trace[0].taken[0], (
        "the eligible-domain schedule did not slow the content phase down")
    assert elig.trace[0].taken[0] == 1, "ceil(6/32) is 1 position at step 1"
    # both still return a fully resolved, identical proof — this changes the ORDER, not the answer
    assert not bool((elig.y == cfg_elig.mask_id).any())
    assert torch.equal(elig.y[0, :PLEN], block.y[0, :PLEN])


def test_max_take_per_step_caps_the_quota_and_still_terminates():
    """The blunt version of the same lever: a cap, with no opinion about what is eligible."""
    out = _run(KnowsTheAnswerAndTheLength(),
               SamplerConfig(steps=32, temperature=0.0, max_take_per_step=1), 0, trace=True)
    assert all(r.taken[0] <= 1 for r in out.trace[:-1]), "a step exceeded the cap"
    assert not bool((out.y == SamplerConfig().mask_id).any())


def test_a_confidence_threshold_never_starves_a_row_and_is_dropped_at_the_last_step():
    """`wu2025fastdllm`'s rule, with `_quota`'s own `min=1` argument applied to it.

    A row that takes nothing makes the trajectory longer than `steps`, at which point the sampler's
    cost stops being a function of its configuration — `_quota`'s docstring makes that argument and
    a threshold that could starve a row would quietly undo it.
    """
    # 0.9 clears nothing on the doubting stub (content confidence is ~0.6), so the floor must fire
    out = _run(KnowsTheAnswerButDoubtsIt(),
               SamplerConfig(steps=32, temperature=0.0, conf_threshold=0.9), 0, trace=True)
    assert all(r.taken[0] >= 1 for r in out.trace), "a row took nothing under the threshold"
    assert not bool((out.y == SamplerConfig().mask_id).any())
    # a threshold everything clears leaves the quota in charge
    loose = _run(KnowsTheAnswerButDoubtsIt(),
                 SamplerConfig(steps=32, temperature=0.0, conf_threshold=0.0), 0, trace=True)
    base = _run(KnowsTheAnswerButDoubtsIt(), SamplerConfig(steps=32, temperature=0.0), 0,
                trace=True)
    assert torch.equal(loose.y, base.y)


def test_quota_keeps_its_three_positional_arguments_for_its_three_external_callers():
    """`gold_path.py` replays this kernel to compute an exact `P(gold | T)`; two tests call it too.

    A positional fourth parameter would break all of them in the one direction nobody checks:
    silently, with a plausible number, in a tool whose whole purpose is to be exact.
    """
    s = ConfidenceSampler(SamplerConfig(steps=32))
    remaining, n0 = torch.tensor([96]), torch.tensor([96])
    assert int(s._quota(remaining, n0, 1)[0]) == 3
    assert int(s._quota(remaining, n0, 1, eligible=torch.tensor([6]))[0]) == 3, (
        "`schedule_domain='block'` must ignore `eligible` entirely")


# ══ guidance ═════════════════════════════════════════════════════════════════════════════════════
class _Counting(KnowsTheAnswerAndTheLength):
    def __init__(self) -> None:
        super().__init__()
        self.n_decode = 0

    def decode(self, enc, y, **k):
        self.n_decode += 1
        return super().decode(enc, y, **k)


def test_guidance_at_scale_one_performs_no_second_pass_at_all():
    """"Off" must mean the pass does not happen, not that its result is the identity.

    `u + 1.0*(c - u)` equals `c` in exact arithmetic and does not equal it bitwise, and the campaign's
    null-variant control would then be measuring floating-point rather than the sampler.
    """
    off = _Counting()
    _run(off, SamplerConfig(steps=32, temperature=0.0), 0)
    on = _Counting()
    ConfidenceSampler(SamplerConfig(steps=32, temperature=0.0, guidance_scale=2.0)).sample(
        on, _batch(), batch_uncond=_batch(), generator=torch.Generator().manual_seed(0))
    assert on.n_decode == 2 * off.n_decode, "the unconditional pass did not run once per step"


def test_guidance_without_an_unconditional_batch_is_refused_rather_than_defaulted():
    """Refuse-don't-default: the sampler will not invent the batch it is being asked to contrast with.

    Building a BASE-dropped batch is `scmd.data.ablate`'s job, reached through
    `scmd.eval.ablations`; a sampler that did it would be M3 answering an M2 question, which is the
    argument `EvalHarness` already makes one layer up.
    """
    with pytest.raises(SampleError, match="batch_uncond"):
        ConfidenceSampler(SamplerConfig(steps=4, guidance_scale=2.0)).sample(
            KnowsTheAnswerAndTheLength(), _batch())


# ══ the counters, and the invariant they must re-prove ═══════════════════════════════════════════
@pytest.mark.parametrize("cfg", [
    SamplerConfig(steps=32, temperature=0.7),
    SamplerConfig(steps=32, temperature=0.7, pad_draw_policy="greedy"),
    SamplerConfig(steps=32, temperature=0.7, pad_draw_policy="remask"),
    SamplerConfig(steps=32, temperature=0.7, top_p=0.55),
    SamplerConfig(steps=32, temperature=0.7, schedule_domain="eligible"),
    SamplerConfig(steps=32, temperature=0.7, conf_threshold=0.5),
])
def test_no_policy_may_reintroduce_content_at_a_position_whose_argmax_is_pad(cfg):
    """GAP-M3-004's invariant, RE-PROVED rather than inherited.

    It was bought with a 31x over-length regression and a fix at `sample.py:264/307`. Every knob
    added since is a chance to lose it silently — `against_argmax` is on `Sampled` for exactly this
    reason, so the check is a comparison rather than an argument about which branch runs.
    """
    for seed in SEEDS:
        assert _run(KnowsTheAnswerButDoubtsIt(), cfg, seed).against_argmax == 0


def test_the_two_defect_counters_disagree_in_the_way_that_separates_the_two_mechanisms():
    """The column whose absence made 194 spliced draws a union of two mechanisms.

    `reports/gaps/S17.json`'s GAP-M3-005 entry says the candidate dump "carries `first_pad` and
    `live_after_first_pad` but no per-position argmax, so the 194 is the union of both". These two
    counters are that argmax, summarised where it happens instead of reconstructed afterwards.
    """
    commit = [_run(KnowsTheAnswerButDoubtsIt(), SamplerConfig(steps=32, temperature=0.7), s)
              for s in SEEDS]
    assert sum(o.pad_against_argmax for o in commit) > 0, "the control produced no F1 events"
    assert all(o.against_argmax == 0 for o in commit)
    fixed = [_run(KnowsTheAnswerButDoubtsIt(),
                  SamplerConfig(steps=32, temperature=0.7, pad_draw_policy="greedy"), s)
             for s in SEEDS]
    assert sum(o.pad_against_argmax for o in fixed) == 0


def test_the_trace_still_changes_nothing_now_that_it_carries_seven_more_columns():
    """`sample.py`'s standing promise, re-checked against the fields added for this campaign.

    The scalar accumulations sit OUTSIDE the `conf_at is not None` block precisely so that this
    stays true; a counter computed only under `trace=True` would make the diagnostic and the run
    two different programs.
    """
    for seed in SEEDS:
        cfg = SamplerConfig(steps=32, temperature=0.7)
        a = _run(KnowsTheAnswerButDoubtsIt(), cfg, seed, trace=False)
        b = _run(KnowsTheAnswerButDoubtsIt(), cfg, seed, trace=True)
        assert torch.equal(a.y, b.y) and torch.equal(a.resolved_at, b.resolved_at)
        assert (a.against_argmax, a.pad_against_argmax) == (b.against_argmax, b.pad_against_argmax)
        assert (a.n_eligible, a.quota_bound_steps) == (b.n_eligible, b.quota_bound_steps)
        assert sum(r.pad_against_argmax[0] for r in b.trace) == b.pad_against_argmax


def test_the_per_step_columns_sum_to_the_scalars_they_summarise():
    """A per-example column and a batch scalar that disagree is a page reporting 13,612 revisions.

    `StepRecord`'s docstring already records that failure for `revise`; these columns arrive with
    the check rather than after it.
    """
    out = _run(KnowsTheAnswerButDoubtsIt(), SamplerConfig(steps=32, temperature=0.7), 0, trace=True)
    assert sum(sum(r.content_taken) for r in out.trace) == out.content_takes
    assert sum(sum(r.pad_taken) for r in out.trace) == out.pad_takes
    assert sum(sum(r.eligible) for r in out.trace) == out.n_eligible
    assert sum(sum(r.quota_bound) for r in out.trace) == out.quota_bound_steps
    assert out.content_takes + out.pad_takes == LY, "every position must be accounted for exactly"


# ══ the AR arm ═══════════════════════════════════════════════════════════════════════════════════
def test_the_ar_arm_has_the_same_defect_and_the_same_repair_and_it_is_not_a_no_op_there():
    """TWO COMMITTED DOCUMENTS SAY THE AR ARM CANNOT SPLICE "BY MECHANISM". IT CAN.

    `honour_pad_argmax` forces `<pad>` where the model WANTS `<pad>`; it leaves the draw untouched
    where the argmax is content. Nothing absorbs afterwards either — `done` is fed only by `eos_id`,
    which is `None` at every call site because the corpus writes no `<eos>`. The AR arm's 0 splices
    in 800 pilot draws is an empirical count at one draw per position against the diffusion arm's
    32, which `sample.py` already states as "32x LESS exposed" and "less exposed is not symmetric".

    So family A's AR half is a real change, and the pre-registered cost lever — cite the committed
    AR payload only if the Stage-1 dump is BITWISE identical — is a measurement rather than a
    formality.
    """
    defect = sum(_pad_deletions(ArSampler(temperature=0.7).sample(
        KnowsTheAnswerButDoubtsItCausal(), _batch(),
        generator=torch.Generator().manual_seed(s)).y[0]) for s in SEEDS)
    assert defect > 0, "the AR control did not splice; the mechanism claim would be right after all"
    for seed in SEEDS:
        out = ArSampler(temperature=0.7, pad_draw_policy="greedy").sample(
            KnowsTheAnswerButDoubtsItCausal(), _batch(),
            generator=torch.Generator().manual_seed(seed))
        assert _pad_deletions(out.y[0]) == 0, f"AR greedy seed {seed} still spliced"
        assert out.pad_against_argmax == 0


def test_the_ar_arm_refuses_remask_rather_than_treating_it_as_greedy():
    """A left-to-right pass has no later step to defer to, so `remask` has no meaning here.

    Accepting it and doing something else would make `--sampler-variant A2_remask_on_pad_draw`
    silently mean two different rules on the two arms of a comparison the project defends as matched.
    """
    with pytest.raises(SampleError, match="remask"):
        ArSampler(pad_draw_policy="remask")


def test_ar_truncation_exists_so_family_b_has_the_matched_pair_story_it_is_preferred_for():
    """`top_p` is the only lever that applies to both arms identically, which is why §7 prefers it."""
    greedy = ArSampler(temperature=0.0).sample(
        KnowsTheAnswerButDoubtsItCausal(), _batch()).y
    for seed in SEEDS:
        out = ArSampler(temperature=0.7, top_k=1).sample(
            KnowsTheAnswerButDoubtsItCausal(), _batch(),
            generator=torch.Generator().manual_seed(seed))
        assert torch.equal(out.y, greedy), f"AR top_k=1 seed {seed} is not greedy"
        assert _pad_deletions(ArSampler(temperature=0.7, top_p=0.55).sample(
            KnowsTheAnswerButDoubtsItCausal(), _batch(),
            generator=torch.Generator().manual_seed(seed)).y[0]) == 0


# ══ refusals ═════════════════════════════════════════════════════════════════════════════════════
@pytest.mark.parametrize("kwargs,match", [
    ({"pad_draw_policy": "gredy"}, "pad_draw_policy"),
    ({"schedule_domain": "eligable"}, "schedule_domain"),
    ({"top_p": 0.0}, "top_p"),
    ({"top_p": 1.5}, "top_p"),
    ({"top_k": -1}, "top_k"),
    ({"max_take_per_step": -1}, "max_take_per_step"),
    ({"conf_threshold": 1.5}, "conf_threshold"),
    ({"guidance_scale": 0.0}, "guidance_scale"),
])
def test_a_misspelled_knob_is_a_refusal_and_not_a_silent_baseline(kwargs, match):
    """The failure this enumeration prevents: `--sampler-variant` typoed into the shipped sampler.

    A run that silently measured the baseline under a variant's name is worse than a crashed one —
    it produces a number, the number is plausible, and the screen's table then contains a row that
    is a duplicate of `baseline` wearing a different label.
    """
    with pytest.raises(SampleError, match=match):
        SamplerConfig(**kwargs)


# ══ the per-position argmax, and the split it makes possible ═════════════════════════════════════
def test_the_sampler_records_whether_each_positions_own_argmax_was_pad():
    """`Sampled.argmax_was_pad` — the column GAP-M3-005's ledger says the candidate dump lacks.

    The stub wants gold at `[0, PLEN)` and `<pad>` after, so the tensor must partition the block the
    same way: content positions carry `False`, the tail carries `True`. A sampler that returned all
    `False` would read as "the model wanted content everywhere", which is the opposite of what the
    pilot measures, and it would flow into the taxonomy as a finding rather than as a bug.
    """
    out = _run(KnowsTheAnswerAndTheLength(), SamplerConfig(steps=32, temperature=0.0), 0)
    assert out.argmax_was_pad is not None and out.argmax_was_pad.shape == out.y.shape
    assert not bool(out.argmax_was_pad[0, :PLEN].any()), "a content position claims a pad argmax"
    assert bool(out.argmax_was_pad[0, PLEN:].all()), "the tail does not claim a pad argmax"


def test_the_two_interior_pad_mechanisms_come_apart_on_a_real_trajectory():
    """End to end: draw at T = 0.7 under the shipped policy, then split the interior pads.

    This is the measurement the pilot could not make. Under `"commit"` some interior pads are drawn
    AGAINST a content argmax (producer a, repairable); under `"greedy"` that count must be zero
    while producer (b) — the fallback's own pads — is untouched, because no policy can reach it.
    """
    from scmd.eval.smoke import structural_row

    def split(policy: str) -> tuple[int, int]:
        against = with_ = 0
        for seed in SEEDS:
            out = _run(KnowsTheAnswerButDoubtsIt(),
                       SamplerConfig(steps=32, temperature=0.7, pad_draw_policy=policy), seed)
            row = structural_row(out.y[0].tolist(), vocab_size=V + K,
                                 argmax_was_pad=out.argmax_was_pad[0].tolist())
            against += row["pad_interior_against_argmax"]
            with_ += row["pad_interior_with_argmax"]
        return against, with_

    commit_against, _ = split("commit")
    greedy_against, _ = split("greedy")
    assert commit_against > 0, "the control produced no producer-(a) pads; the split is untested"
    assert greedy_against == 0, "`greedy` left a drawn pad at a content-argmax position"


def test_the_ar_arm_reports_the_same_column_so_the_two_arms_can_be_split_the_same_way():
    """A comparison the project defends as matched needs the same instrument on both sides."""
    out = ArSampler(temperature=0.0).sample(KnowsTheAnswerButDoubtsItCausal(), _batch())
    assert out.argmax_was_pad is not None and out.argmax_was_pad.shape == out.y.shape
    assert not bool(out.argmax_was_pad[0, :PLEN].any())
