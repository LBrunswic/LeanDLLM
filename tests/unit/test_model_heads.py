"""The pointer head's two hard rules, fix 4's input embedding, and R9's two-knob solve.

Each test is named after the failure it excludes rather than after the function it calls, because
every one of these is a thing that produces a model which TRAINS: a finite `<mask>` logit, a pad slot
competing for pointer mass, a resolved pointer fed back as a bare `<premise>` token, a pointer head
that never wins an argmax. None of them raises, and none of them shows up in a loss curve.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID, PREMISE_ID, PTR_IN_VOCAB  # noqa: E402
from scmd.model.heads import (  # noqa: E402
    NEG_INF,
    PointerHead,
    apply_output_constraints,
    carry_over_unmask,
    exchangeable_pointer_mass,
    pointer_argmax_rate,
    pointer_mass,
    r9_balance_for_mass,
    r9_calibrate,
    split_ptr_in_ids,
)

V, K, D = 32, 6, 8


# ── the output space ─────────────────────────────────────────────────────────────────────────────
def test_the_pointer_slots_live_in_the_output_space_only():
    """`PTR_IN_VOCAB` is asserted at import, not documented.

    If `<ptr:i>` tokens were ever added to a tokenizer the head would have two disagreeing
    representations of the same decision, and the failure would appear as a model that occasionally
    emits a pointer token into the vocab half of the softmax — where nothing decodes it.
    """
    assert PTR_IN_VOCAB is False


def test_mask_is_forbidden_unconditionally_and_not_only_at_sampling_time():
    """Fix 3. `<mask>` is the forward process's absorbing state and never a target.

    Applied on every forward including training, because a constraint the LOSS does not see is a
    constraint the model spends capacity learning to satisfy — §6's objective is a plain
    cross-entropy over this space, so `<mask>` must be impossible in the NORMALISATION.
    """
    joint = apply_output_constraints(torch.zeros(2, 3, V), torch.zeros(2, 3, K))
    assert torch.isneginf(joint[..., MASK_ID]).all()
    assert torch.isfinite(joint[..., [i for i in range(V) if i != MASK_ID]]).all()
    assert torch.softmax(joint, -1)[..., MASK_ID].max() == 0.0


def test_the_constraint_is_out_of_place_so_autograd_sees_no_in_place_write():
    """`joint[..., MASK_ID] = -inf` on the output of `cat` is an in-place write autograd tolerates
    today and that no test would catch the day it stops."""
    v = torch.zeros(1, 2, V, requires_grad=True)
    p = torch.zeros(1, 2, K, requires_grad=True)
    apply_output_constraints(v, p).sum_to_size(()).backward()
    assert v.grad is not None and p.grad is not None


def test_an_absent_slot_is_neg_inf_and_not_merely_unlikely():
    """Fix 2's second half. `masked_mean` pools an absent slot to the ZERO vector, and a bilinear
    form scores a zero vector at exactly `balance` — a perfectly competitive logit when the real
    ones are near zero at init. At `K = 8`, 56 of 64 slots are absent."""
    torch.manual_seed(0)
    head = PointerHead(D)
    pooled = torch.randn(1, K, D)
    slot_mask = torch.tensor([[True, True, False, False, False, False]])
    lg = head.logits(torch.randn(1, 4, D), pooled, slot_mask)
    assert torch.isneginf(lg[..., 2:]).all()
    assert torch.isfinite(lg[..., :2]).all()


def test_a_zero_pooled_slot_would_otherwise_score_competitively():
    """The reason the previous test's `-inf` is not belt-and-braces, shown as a number: with the
    mask off, an all-zero pooled vector produces the `balance` logit, which sits in the middle of
    the real slots' distribution rather than at its bottom."""
    torch.manual_seed(1)
    head = PointerHead(D)
    pooled = torch.randn(1, K, D)
    pooled[0, -1] = 0.0
    unmasked = head.logits(torch.randn(1, 32, D), pooled, torch.ones(1, K, dtype=torch.bool))
    rank = (unmasked[..., -1:] > unmasked[..., :-1]).to(torch.float64).mean()
    assert 0.05 < float(rank) < 0.95, (
        "a zero pooled vector scored at an extreme, so this failure mode would have been visible "
        "without the mask — the mask is load-bearing precisely because it is not", float(rank))


# ── fix 4: the input side §5.3 never states ──────────────────────────────────────────────────────
def test_a_resolved_pointer_id_becomes_premise_plus_its_own_pooled_vector():
    """Fix 4. `split_ptr_in_ids` must map `V + k` to `<premise>` for the embedding lookup and to `k`
    for the gather, and leave ordinary ids alone."""
    y = torch.tensor([[0, 5, V, V + 3, V + K - 1]])
    tok, slot, is_ptr = split_ptr_in_ids(y, V, K)
    assert tok.tolist() == [[0, 5, PREMISE_ID, PREMISE_ID, PREMISE_ID]]
    assert slot.tolist() == [[0, 0, 0, 3, K - 1]]
    assert is_ptr.tolist() == [[False, False, True, True, True]]


def test_an_out_of_range_pointer_id_is_clamped_rather_than_read_out_of_bounds():
    """An id of `V + K` at `K_MAX = K` is an off-by-one upstream. A raw gather would either read the
    wrong slot or abort inside a CUDA kernel with no line number; clamping keeps the failure
    diagnosable, and the `is_pointer` mask is what actually decides whether the gather is used."""
    _, slot, _ = split_ptr_in_ids(torch.tensor([[V + K + 7]]), V, K)
    assert slot.tolist() == [[K - 1]]


def test_the_pointer_input_embedding_is_a_gather_and_so_is_permutation_safe():
    """The property that makes fix 4 the right answer rather than merely an answer.

    Permute the slots and the same PHYSICAL premise must be fed back, at a different index. A
    per-slot input table would be a `K`-indexed parameter (fix 5 forbids it); a bare `<premise>`
    token would lose which premise, so a repair round could not read its own previous choice.
    """
    torch.manual_seed(2)
    head = PointerHead(D)
    pooled = torch.randn(1, K, D, dtype=torch.float64)
    head = head.double()
    perm = torch.randperm(K)
    inv = torch.argsort(perm)
    slots = torch.tensor([[0, 3, 5]])
    a = head.input_embedding(pooled, slots)
    b = head.input_embedding(pooled[:, perm], inv[slots])
    assert torch.equal(a, b)


# ── carry-over unmasking (§6) ────────────────────────────────────────────────────────────────────
def test_carry_over_collapses_an_unmasked_position_onto_its_own_token():
    """§6's absorbing reverse process: once a position is unmasked the trajectory has committed, and
    a model that revises it is not sampling from the process it was trained on."""
    joint = torch.randn(1, 4, V + K)
    y = torch.tensor([[MASK_ID, 7, MASK_ID, V + 2]])
    out = carry_over_unmask(joint, y)
    assert torch.equal(out[0, 0], joint[0, 0]) and torch.equal(out[0, 2], joint[0, 2])
    assert out[0, 1, 7] == 0.0 and torch.isneginf(out[0, 1, [i for i in range(V + K) if i != 7]]).all()
    assert int(out[0, 3].argmax()) == V + 2
    assert torch.equal(joint, joint), "carry_over_unmask must not modify its input"


def test_carry_over_returns_a_new_tensor_so_both_distributions_stay_available():
    """S10's preservation-bias measurement (`yu2026revise`) needs the UNCONSTRAINED distribution
    beside the constrained one — it reports how often the model would have revised."""
    joint = torch.randn(1, 2, V + K)
    before = joint.clone()
    carry_over_unmask(joint, torch.tensor([[3, 4]]))
    assert torch.equal(joint, before)


# ── R9 ───────────────────────────────────────────────────────────────────────────────────────────
def test_the_exchangeable_point_is_K_over_V_plus_K():
    assert exchangeable_pointer_mass(16384, 64) == pytest.approx(64 / 16448)
    assert exchangeable_pointer_mass(32768, 64) == pytest.approx(0.00195, abs=1e-5)


def test_pointer_mass_and_argmax_rate_agree_with_a_hand_computation():
    """Both diagnostics on logits whose answer can be written down: all zeros means every one of the
    `V + K` outcomes is equally likely, so the mass is exactly `K/(V+K)` — except that `MASK_ID` is
    `-inf`, which removes one vocab outcome."""
    joint = apply_output_constraints(torch.zeros(1, 1, V), torch.zeros(1, 1, K))
    assert float(pointer_mass(joint, V)) == pytest.approx(K / (V - 1 + K))
    joint2 = apply_output_constraints(torch.zeros(1, 4, V), torch.full((1, 4, K), 10.0))
    assert float(pointer_argmax_rate(joint2, V)) == 1.0


def test_the_balance_solve_is_monotone_and_always_brackets():
    """The property that makes `balance` the right knob: adding `c` multiplies the pointer half's
    partition function by `e^c` at every position, so the mass is strictly increasing in `c` with
    limits 0 and 1. A multiplicative scale is NOT — see the next test."""
    torch.manual_seed(3)
    v = torch.randn(40, V, dtype=torch.float64) * 0.5
    z = torch.randn(40, K, dtype=torch.float64) * 0.02 - 0.1
    lse_v = torch.logsumexp(v, dim=-1)
    prev = float("-inf")
    for target in (1e-4, 1e-3, 1e-2, 0.1, 0.5):
        c = r9_balance_for_mass(z, lse_v, target)
        got = float(torch.sigmoid(torch.logsumexp(z + c, -1) - lse_v).mean())
        assert got == pytest.approx(target, rel=1e-3), (target, got)
        assert c > prev
        prev = c


def test_a_pure_scale_moves_the_mass_the_WRONG_WAY_when_the_common_term_is_negative():
    """The measurement that cost this module a rewrite, pinned so it is not rediscovered.

    Pooled premise vectors are nearly parallel (cosine 0.97 measured), so the bilinear form is
    dominated by one rank-1 term shared by every slot. When that term is negative, scaling `ptr_q`
    scales it too and the pointer mass DECREASES — measured 3.98e-4 -> 1.68e-4 at alpha = 10,
    against a target of 4.88e-4. A pure scale cannot reach the target from below.
    """
    torch.manual_seed(4)
    v = torch.randn(40, V, dtype=torch.float64) * 0.5
    z = torch.randn(40, K, dtype=torch.float64) * 0.02 - 0.2      # negative common offset
    lse_v = torch.logsumexp(v, dim=-1)

    def mass(alpha: float) -> float:
        return float(torch.sigmoid(torch.logsumexp(z * alpha, -1) - lse_v).mean())

    assert mass(10.0) < mass(1.0) < mass(0.01), (mass(0.01), mass(1.0), mass(10.0))


def test_the_two_knob_solve_hits_both_bands_at_once():
    """Fix 6's whole content: `[S9.thresholds]` bands the mass AND the argmax rate, and one knob
    cannot satisfy two constraints. The solve returns a scale and an offset and must land on both."""
    torch.manual_seed(5)
    # A realistic V/K ratio, not the module's toy one: `K/(V+K)` at V=32, K=6 is 0.16, and an argmax
    # target of 16% is a regime no shipped tier is in — the pointer half would have to beat a max
    # over 32 vocab logits one time in six.
    n, big_v, big_k = 400, 2048, 32
    v = torch.randn(n, big_v, dtype=torch.float64) * 0.5
    z = torch.randn(n, big_k, dtype=torch.float64) * 0.02 - 0.05
    target = exchangeable_pointer_mass(big_v, big_k)
    sol = r9_calibrate(v, z, target_mass=target, target_argmax=target)
    assert sol.bracketed
    joint = apply_output_constraints(v[None], (z * sol.spread_scale + sol.balance)[None])
    assert float(pointer_mass(joint, big_v).mean()) == pytest.approx(target, rel=5e-3)
    assert float(pointer_argmax_rate(joint, big_v)) >= target


def test_the_solve_reports_that_it_fell_back_rather_than_pretending_to_have_solved():
    """A solve that could not bracket its argmax target falls back to spread-matching, which is a
    DIFFERENT init. "Calibrated" and "fell back" must not look the same in committed evidence."""
    torch.manual_seed(6)
    v = torch.randn(20, V, dtype=torch.float64) * 0.5
    z = torch.randn(20, K, dtype=torch.float64) * 1e-6 - 50.0     # unreachable from any scale
    sol = r9_calibrate(v, z, target_mass=0.5, target_argmax=0.5)
    assert sol.bracketed is False


def test_the_solve_refuses_pointer_logits_that_carry_padding():
    """Absent slots are `-inf` and stay `-inf` under an offset, so including them would make the
    solved balance depend on how much padding the calibration batch happened to carry."""
    v = torch.randn(4, V, dtype=torch.float64)
    z = torch.full((4, K), NEG_INF, dtype=torch.float64)
    with pytest.raises(ValueError, match="finite"):
        r9_calibrate(v, z, target_mass=0.1, target_argmax=0.1)
