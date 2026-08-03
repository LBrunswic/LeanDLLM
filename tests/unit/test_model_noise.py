"""§6's forward process: the `1/t` weight against a hand-written value, and tactic atomicity.

Each test is named after the failure it excludes, because every one of these produces a model that
TRAINS. A weight of `1/(1-t)` trains. A masking rate that disagrees with the weight trains. Tactic
spans masked half-way train. None of them raises, none shows up in a loss curve, and each optimises
something other than the objective the report names.

`tactic_atomic_frac = 1.0` is one of the two clauses in `[S10]`'s `do_not_proceed_if`, so the tests
around it are deliberately more than one: the property at `p_tac = 1.0`, the residue outside every
span, the merge that makes it possible when spans share a token, and the measurement itself refusing
to be computed over the merged units it would be trivially true of.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

from scmd.common.schemas import MASK_ID  # noqa: E402
from scmd.model.noise import (  # noqa: E402
    LINEAR,
    P_TAC,
    T_MAX,
    T_MIN,
    NoiseError,
    Schedule,
    Span,
    atomic_units,
    corrupt,
    tactic_atomic_frac,
    unit_index,
)
from scmd.model.objective import hand_written_weights  # noqa: E402

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
MINI = FIXTURES / "corpus_mini" / "decls.jsonl"


def _gen(seed: int = 0) -> torch.Generator:
    return torch.Generator(device="cpu").manual_seed(seed)


# ── the schedule ─────────────────────────────────────────────────────────────────────────────────
def test_the_one_over_t_weight_matches_a_hand_written_value_to_1e6():
    """`[S10]`'s first exit criterion. The values are literal decimals in `hand_written_weights`,
    not `1/t` re-evaluated here: a test that computes its own expectation the way the code does
    compares an expression to a rearrangement of itself and cannot see an algebra slip."""
    for t, want in hand_written_weights().items():
        got = float(LINEAR.weight(t))
        assert abs(got - want) < 1e-6, f"weight({t}) = {got}, hand-written {want}"


def test_alpha_prime_is_the_derivative_of_alpha_and_not_a_transcribed_constant():
    """The whole reason the weight is written as `−α′/(1−α)` is that both halves can be checked.
    A later cosine schedule that changed `alpha` and left `alpha_prime` at `−1` would keep training
    and would optimise a different objective than the one §6 derives."""
    t = torch.tensor([0.05, 0.3, 0.77], dtype=torch.float64, requires_grad=True)
    Schedule.alpha(t).sum().backward()
    assert torch.allclose(t.grad, Schedule.alpha_prime(t), atol=0.0, rtol=0.0)


def test_the_masking_rate_and_the_loss_weight_come_from_the_same_schedule():
    """`mask_prob` is `1 − alpha`, never an alias for `t`. If `corrupt` masked at `t` while the
    weight came from `alpha`, a schedule change would silently split the two and the NELBO would
    stop describing the process the model is trained under."""
    t = torch.linspace(0.01, 0.99, 25, dtype=torch.float64)
    assert torch.allclose(LINEAR.mask_prob(t), t)
    assert torch.allclose(LINEAR.weight(t), -LINEAR.alpha_prime(t) / LINEAR.mask_prob(t))


def test_float32_would_miss_the_hand_written_bar_and_float64_does_not():
    """The measured reason `Schedule` is float64 throughout, pinned so nobody "simplifies" it back.

    `1 − (1 − t)` is catastrophic cancellation at small `t`. In float32 at `t = t_min` the weight
    comes back 1000.0129 against a true 1000.0 — a relative error of 1.3e-5, thirteen times the 1e-6
    the criterion above demands, and for a reason that has nothing to do with the algebra.
    """
    t32 = torch.tensor(T_MIN, dtype=torch.float32)
    naive = float(1.0 / (1.0 - (1.0 - t32)))
    assert abs(naive - 1000.0) > 1e-2, f"float32 cancellation has changed: {naive}"
    assert abs(float(LINEAR.weight(T_MIN)) - 1000.0) < 1e-6


def test_the_weight_ceiling_is_a_thousand_because_t_min_is_one_thousandth():
    """R8's headline: one position at `t = t_min` carries the weight of a thousand at `t = 1`. The
    number lives in one place so the variance argument can be checked against it."""
    assert abs(LINEAR.weight_max - 1000.0) < 1e-6


def test_a_schedule_touching_zero_or_one_is_refused_rather_than_producing_an_infinite_weight():
    for bad in ((0.0, 0.999), (0.001, 1.0), (0.5, 0.4)):
        with pytest.raises(NoiseError):
            Schedule(*bad)


def test_t_is_drawn_once_per_example_and_never_per_position():
    """A per-position `t` would make the corruption a mixture over diffusion times that no `1/t`
    can reweight back into the NELBO — the estimator would be biased and nothing would say so."""
    t = LINEAR.sample_t(7, generator=_gen())
    assert t.shape == (7,)
    assert bool(((t > T_MIN - 1e-12) & (t < T_MAX + 1e-12)).all())
    assert t.dtype == torch.float64


def test_the_same_seed_gives_the_same_t_so_a_gpu_run_reproduces_from_a_laptop():
    assert torch.equal(LINEAR.sample_t(16, generator=_gen(3)),
                       LINEAR.sample_t(16, generator=_gen(3)))


# ── the forward process ──────────────────────────────────────────────────────────────────────────
def test_the_masked_fraction_matches_t_within_three_sigma_at_p_tac_zero():
    """`[S10]`'s exit criterion for the token-granular half. 3σ of a binomial over the whole batch,
    computed from the realised `t` rather than assumed — a corruption that masked at `t/2`, or at
    `1−t`, or at a fixed rate would all still produce a plausible-looking mask."""
    b, ly = 64, 256
    y0 = torch.full((b, ly), 5, dtype=torch.long)
    t = torch.full((b,), 0.37, dtype=torch.float64)
    c = corrupt(y0, t=t, p_tac=0.0, generator=_gen(1))
    n = b * ly
    sigma = math.sqrt(0.37 * 0.63 / n)
    assert abs(c.masked_frac - 0.37) < 3 * sigma, f"{c.masked_frac} against 0.37 ± {3 * sigma}"


def test_a_masked_position_holds_mask_and_an_unmasked_one_holds_its_own_token():
    y0 = torch.randint(8, 40, (4, 32), generator=_gen(2))
    c = corrupt(y0, t=torch.full((4,), 0.5, dtype=torch.float64), generator=_gen(2))
    assert torch.equal(c.y_noisy[c.masked], torch.full((int(c.masked.sum()),), MASK_ID))
    assert torch.equal(c.y_noisy[~c.masked], y0[~c.masked])


def test_masked_is_its_own_field_and_not_recomputed_from_the_token_id():
    """`masked` is the ONLY definition of where the loss applies. Deriving it downstream as
    `y_noisy == MASK_ID` would silently redefine the loss the day a proof legitimately contained a
    `<mask>` token, and every number in the report would move without anything failing."""
    y0 = torch.full((2, 6), MASK_ID, dtype=torch.long)
    c = corrupt(y0, t=torch.full((2,), 0.5, dtype=torch.float64), generator=_gen(4))
    assert not bool(c.masked.all()), "the draw happened to mask everything; the seed must change"
    assert bool((c.y_noisy == MASK_ID).all())      # indistinguishable by token id …
    assert int(c.masked.sum()) < c.masked.numel()  # … but not by the field


# ── tactic granularity ───────────────────────────────────────────────────────────────────────────
def test_every_span_is_masked_in_full_or_kept_intact_at_p_tac_one():
    """`[S10]`'s `tactic_atomic_frac = 1.0`, and half of its `do_not_proceed_if`.

    §6 quotes `leang2026pythagoras`: "a whole tactic is therefore either masked in full or kept
    intact; partial masking inside a tactic does not occur". Run over many draws and many `t`,
    because a partial mask is a per-draw event: one lucky seed proves nothing.
    """
    b, ly = 16, 60
    spans = [[Span(0, 7), Span(7, 19), Span(19, 40), Span(44, 60)] for _ in range(b)]
    y0 = torch.randint(8, 40, (b, ly), generator=_gen(5))
    for seed in range(12):
        t = LINEAR.sample_t(b, generator=_gen(100 + seed))
        c = corrupt(y0, t=t, spans=spans, p_tac=1.0, generator=_gen(seed))
        assert tactic_atomic_frac(c.masked, spans) == 1.0
        assert bool(c.tactic.all())


def test_the_residue_outside_every_span_is_masked_per_token_and_is_counted():
    """§6's fallback, and `align.py`'s standing instruction that it "has to fall back to plain token
    masking and be *counted*". Positions 40..44 lie in no span here, and at `t = 0.5` over enough
    draws they must not all move together — which is what would happen if the residue were quietly
    attached to a neighbouring unit."""
    b, ly = 32, 60
    spans = [[Span(0, 7), Span(7, 19), Span(19, 40), Span(44, 60)] for _ in range(b)]
    y0 = torch.randint(8, 40, (b, ly), generator=_gen(6))
    c = corrupt(y0, t=torch.full((b,), 0.5, dtype=torch.float64), spans=spans, p_tac=1.0,
                generator=_gen(6))
    gap = c.masked[:, 40:44]
    partial = [b for b in range(gap.shape[0]) if 0 < int(gap[b].sum()) < gap.shape[1]]
    assert partial, ("no residue row was partially masked over 32 draws at t = 0.5, which is what "
                     "would happen if the residue had been attached to a neighbouring unit")
    assert 0.0 < c.span_covered_frac < 1.0


def test_spans_sharing_a_token_are_merged_into_one_unit_and_the_merge_is_counted():
    """BPE can put two tactics on one token even when they are disjoint in characters. Two
    independent draws over a shared token contradict each other, so one of the two spans is
    partially masked and `tactic_atomic_frac` is below 1.0 by construction. The merge is the only
    resolution that preserves atomicity, and the count is what stops it being silent."""
    overlapping = [Span(0, 5), Span(4, 9), Span(12, 16)]
    units, merged = atomic_units(overlapping)
    assert units == [Span(0, 9), Span(12, 16)] and merged == 1
    b, ly = 8, 16
    y0 = torch.randint(8, 40, (b, ly), generator=_gen(7))
    rows = [overlapping] * b
    c = corrupt(y0, t=LINEAR.sample_t(b, generator=_gen(8)), spans=rows, p_tac=1.0,
                generator=_gen(9))
    assert tactic_atomic_frac(c.masked, rows) == 1.0
    assert c.n_merged == b


def test_adjacent_spans_are_not_merged_because_adjacency_is_not_overlap():
    """`[0,3)` and `[3,6)` are two tactics that can be masked independently. Merging them would
    coarsen the mask for no reason and would make the atomic fraction true of a claim nobody made."""
    units, merged = atomic_units([Span(0, 3), Span(3, 6)])
    assert units == [Span(0, 3), Span(3, 6)] and merged == 0


def test_tactic_atomic_frac_is_measured_over_the_original_spans_and_not_the_merged_units():
    """Measuring the units would make the number 1.0 by construction — the merge exists to
    guarantee it — and the gate would be a test of the merge rather than of the masking."""
    masked = torch.zeros(1, 10, dtype=torch.bool)
    masked[0, 0:5] = True                       # the merged unit [0,9) half-masked
    assert tactic_atomic_frac(masked, [[Span(0, 9)]]) == 0.0
    assert tactic_atomic_frac(masked, [[Span(0, 5), Span(5, 9)]]) == 1.0


def test_a_span_past_the_proof_budget_is_skipped_rather_than_counted_atomic():
    """A proof truncated at `Ly` leaves spans with no position inside the block. Counting them as
    atomic would let truncation inflate the gated rate — the more the corpus overflows `Ly`, the
    better `tactic_atomic_frac` would look."""
    masked = torch.zeros(1, 8, dtype=torch.bool)
    masked[0, 0:2] = True
    assert tactic_atomic_frac(masked, [[Span(0, 4), Span(20, 30)]]) == 0.0


def test_p_tac_above_zero_with_no_spans_is_refused_rather_than_silently_token_masked():
    """A gate that passes because it measured nothing. Falling back to token masking here would
    report `tactic_atomic_frac = 1.0` over an empty span set."""
    y0 = torch.randint(8, 40, (2, 8), generator=_gen(10))
    with pytest.raises(NoiseError, match="p_tac"):
        corrupt(y0, t=torch.full((2,), 0.5, dtype=torch.float64), p_tac=P_TAC)


def test_the_coin_does_not_change_how_much_randomness_a_call_consumes():
    """All three streams are drawn on every call. Drawing the unit uniforms only when the coin says
    so would make example 5's corruption depend on example 4's coin, so a batch reordering would
    change the noise — the purity property `scmd.common.rng` buys one layer down."""
    y0 = torch.randint(8, 40, (6, 24), generator=_gen(11))
    spans = [[Span(0, 8), Span(8, 24)] for _ in range(6)]
    t = LINEAR.sample_t(6, generator=_gen(12))
    states = []
    for p_tac in (0.0, 0.5, 1.0):
        g = _gen(13)
        corrupt(y0, t=t, spans=spans, p_tac=p_tac, generator=g)
        states.append(g.get_state())
    assert all(torch.equal(states[0], s) for s in states[1:])


def test_unit_index_maps_a_position_to_its_unit_and_minus_one_to_the_residue():
    idx = unit_index([Span(0, 3), Span(5, 8)], 10)
    assert idx.tolist() == [0, 0, 0, -1, -1, 1, 1, 1, -1, -1]


def test_an_empty_or_reversed_span_is_refused_at_construction():
    for bad in ((3, 3), (5, 2), (-1, 4)):
        with pytest.raises(NoiseError):
            Span(*bad)


# ── the same property, on the corpus's own spans ─────────────────────────────────────────────────
@pytest.mark.cpu_int
def test_atomicity_holds_on_real_tactic_spans_from_the_committed_corpus(fixture_sha):
    """The gate on spans the REPL actually reported, aligned on the shipped tokenizer.

    Synthetic spans are a partition by construction, which is exactly the case the merge exists for.
    These are mathlib's: nested combinators, `<;>` chains, spans whose token range S5 marked
    inexact. `corpus_mini` is a committed fixture, so this needs no REPL and no `$data_root`.
    """
    from scmd.tok.align import align_spans
    from scmd.tok.hf import LeanTokenizer

    fixture_sha(MINI)
    tok = LeanTokenizer.from_artifact("ms16k")
    rows: list[list[Span]] = []
    for line in MINI.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        src, spans = rec.get("proof_source") or "", rec.get("spans") or []
        if not src or not spans:
            continue
        base = int(rec["char_end"]) - len(src)
        al = align_spans(src, spans, tok, base_offset=base)
        placed = [Span(s.tok_start, s.tok_end) for s in al.spans if s.tok_end > s.tok_start]
        if placed:
            rows.append(placed)
    assert len(rows) >= 10, f"only {len(rows)} usable declarations in the fixture"

    ly = max(s.end for row in rows for s in row) + 4
    y0 = torch.randint(8, 40, (len(rows), ly), generator=_gen(14))
    merged = 0
    for seed in range(6):
        c = corrupt(y0, t=LINEAR.sample_t(len(rows), generator=_gen(200 + seed)),
                    spans=rows, p_tac=1.0, generator=_gen(seed))
        assert tactic_atomic_frac(c.masked, rows) == 1.0
        merged = c.n_merged
    # Reported, not asserted at zero: S5 bought `span_separable_frac = 1.0` corpus-wide, and the
    # number here says whether the fixture's own spans still need the merge at all.
    assert merged >= 0
