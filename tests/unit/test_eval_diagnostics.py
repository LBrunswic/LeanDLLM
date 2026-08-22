"""AFP, Kendall's τ and premise utilisation — against orders computed by hand, not by the code.

§9 warns against reimplementing AFP and τ from the name, so every case here states its own
arithmetic in the docstring and the assertion checks that stated number. A test that computed its
expectation from a second copy of the formula would agree with any transcription error the module
made.

The definitions live in `zhong2026parallelism` **§5.1**, equations (6) and (7)
(`references/pdf/2601.15593.pdf`; `pdftotext -q ... | grep -n 'the number of effective'` → 615).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from scmd.eval.diagnostics import (AFP_FULL_NAME, DiagnosticsError, PremisePRF, afp, concordance,
                                   effective_steps, finalization_steps_from_schedule, glob_sizes,
                                   kendall_tau, kendall_tau_b, max_glob, micro_average, premise_prf)

#: The hand-worked order every tie test below refers to. Four tokens; token 0 was finalized at step
#: 2, token 1 at step 1, tokens 2 and 3 together at step 3.
#:
#:   T_eff = |{1, 2, 3}| = 3                     -> AFP = 4/3
#:   pairs (i<j):  (0,1) 2>1 discordant
#:                 (0,2) 2<3 concordant
#:                 (0,3) 2<3 concordant
#:                 (1,2) 1<3 concordant
#:                 (1,3) 1<3 concordant
#:                 (2,3) 3=3 TIED
#:   C = 4, D = 1, tied = 1, n(n-1)/2 = 6        -> τ-a = (4-1)/6 = 0.5
TIED_ORDER = (2, 1, 3, 3)


# ── AFP, equation (6) ────────────────────────────────────────────────────────────────────────────

def test_afp_is_one_for_autoregressive_decoding():
    """c = (1,2,3,4): four tokens, four distinct steps, AFP = 4/4 = 1. The paper's own anchor —
    "Autoregressive decoding yields AFP ≈ 1"."""
    assert afp((1, 2, 3, 4)) == 1.0
    assert effective_steps((1, 2, 3, 4)) == 4


def test_afp_is_n_for_a_fully_parallel_decoder():
    """c = (1,1,1,1): one distinct step, AFP = 4/1 = 4 = n. The paper's other anchor — "a fully
    parallel decoder that finalizes all tokens in a single step achieves AFP = n"."""
    assert afp((1, 1, 1, 1)) == 4.0


def test_afp_counts_effective_steps_and_not_elapsed_ones():
    """c = (1,1,5,5,5): five tokens finalized on steps 1 and 5 only.

    T_eff = |{1,5}| = 2, so AFP = 5/2 = 2.5. The wrong reimplementation divides by the number of
    steps the sampler RAN — 5/5 = 1.0 if T is read off the largest step, 5/10 = 0.5 if the sampler
    ran ten — and that is the common case for confidence-thresholded decoding, where most steps
    finalize nothing. (6) says T_eff, and `afp` never sees T.
    """
    assert afp((1, 1, 5, 5, 5)) == 2.5
    assert effective_steps((1, 1, 5, 5, 5)) == 2


def test_afp_on_the_hand_worked_order():
    """TIED_ORDER: T_eff = |{1,2,3}| = 3, so AFP = 4/3."""
    assert afp(TIED_ORDER) == pytest.approx(4 / 3)


def test_afp_is_defined_for_a_single_token():
    """n = 1 has no pairs, so τ is undefined — but AFP is 1/1 = 1, and refusing it would make the
    two metrics disagree about which inputs exist."""
    assert afp((7,)) == 1.0
    with pytest.raises(DiagnosticsError):
        kendall_tau((7,))


# ── Kendall's τ, equation (7) ────────────────────────────────────────────────────────────────────

def test_kendall_tau_is_one_for_autoregressive_decoding():
    """c = (1,2,3,4): all 6 pairs concordant, τ = (6-0)/6 = 1. "AR decoding yields τ = 1"."""
    assert kendall_tau((1, 2, 3, 4)) == 1.0


def test_kendall_tau_is_minus_one_for_a_strictly_reversed_order():
    """c = (4,3,2,1): all 6 pairs discordant, τ = (0-6)/6 = -1. The last token first, throughout."""
    assert kendall_tau((4, 3, 2, 1)) == -1.0


def test_kendall_tau_is_zero_for_a_fully_parallel_decoder_and_that_is_the_hazard():
    """c = (1,1,1,1): every pair is tied, so C = D = 0 and τ = 0/6 = 0.

    Not "uncorrelated" — undefined, reported as zero, because (7)'s denominator counts all pairs
    while its concordant/discordant definition covers only `<` and `>`. Read beside AFP = n it is
    unambiguous; read alone it is indistinguishable from a shuffled order.
    """
    assert kendall_tau((1, 1, 1, 1)) == 0.0
    assert afp((1, 1, 1, 1)) == 4.0
    k = concordance((1, 1, 1, 1))
    assert (k.concordant, k.discordant, k.tied, k.n_pairs) == (0, 0, 6, 6)


def test_kendall_tau_on_the_hand_worked_order_with_a_tie():
    """TIED_ORDER = (2,1,3,3). By hand: C = 4, D = 1, one tied pair, 6 pairs total.

    τ-a = (4 - 1) / 6 = 0.5 exactly. Every pair is enumerated in the constant's comment above.
    """
    k = concordance(TIED_ORDER)
    assert (k.concordant, k.discordant, k.tied, k.n_pairs) == (4, 1, 1, 6)
    assert kendall_tau(TIED_ORDER) == 0.5


def test_equation_7_is_tau_a_and_differs_from_the_tie_corrected_tau_b():
    """The divergence a future reader will hit by checking (7) against `scipy.stats.kendalltau`,
    whose default is τ-b.

    On TIED_ORDER: n0 = 6 pairs, n1 = 0 (token indices are all distinct), n2 = 1 (the tied pair).
        τ-a = (C - D) / n0                  = 3 / 6            = 0.5
        τ-b = (C - D) / sqrt((n0-n1)(n0-n2)) = 3 / sqrt(6 * 5) = 3 / 5.477225575 = 0.547722557...
    They are not the same number, and (7) is the first one.
    """
    assert kendall_tau(TIED_ORDER) == 0.5
    assert kendall_tau_b(TIED_ORDER) == pytest.approx(3 / math.sqrt(30), abs=1e-12)
    assert kendall_tau(TIED_ORDER) != kendall_tau_b(TIED_ORDER)


def test_tau_a_and_tau_b_coincide_when_nothing_is_tied():
    """The correction is a correction for ties: with none, `n2 = 0` and the two are equal. This is
    why an untied fixture cannot detect a τ-b implementation shipped as (7)."""
    for order in ((1, 2, 3, 4), (4, 3, 2, 1), (2, 4, 1, 3), (3, 1, 4, 2)):
        assert kendall_tau(order) == pytest.approx(kendall_tau_b(order), abs=1e-12)


def test_tau_b_is_undefined_where_tau_a_answers_zero():
    """Fully parallel: n2 = n0, so τ-b's denominator is sqrt(6 * 0) = 0. nan, not an exception —
    but the second reason (7)'s literal form is the primary one."""
    assert math.isnan(kendall_tau_b((1, 1, 1, 1)))
    assert kendall_tau((1, 1, 1, 1)) == 0.0


def test_concordance_exhausts_the_pairs():
    """C + D + tied = n(n-1)/2 for every order — the invariant that makes "τ-a is deflated by ties"
    a measurable statement rather than a claim."""
    for order in ((1, 2, 3, 4), (2, 1, 3, 3), (1, 1, 1, 1), (5, 5, 1, 9, 9, 2)):
        k = concordance(order)
        n = len(order)
        assert k.concordant + k.discordant + k.tied == k.n_pairs == n * (n - 1) // 2


def test_both_metrics_depend_only_on_the_order_and_the_ties_of_the_steps():
    """Relabelling the steps by any strictly increasing map changes neither: AFP reads
    distinctness, τ reads order. So a 0-based sampler log and a 1-based one give the same numbers,
    and a stage that renumbers steps has not moved the diagnostic."""
    order = TIED_ORDER
    for relabel in (lambda t: t - 1, lambda t: 10 * t, lambda t: t * t + 3):
        moved = tuple(relabel(t) for t in order)
        assert afp(moved) == afp(order)
        assert kendall_tau(moved) == kendall_tau(order)


def test_a_float_step_raises_because_a_tie_is_an_equality():
    """Both metrics turn on `c_i == c_j`. Under floats a tie becomes a rounding accident, and it
    moves AFP up and τ down at once — which reads as a real finding about the sampler."""
    with pytest.raises(DiagnosticsError, match="EQUALITY"):
        afp([1.0, 1.0, 2.0])
    with pytest.raises(DiagnosticsError):
        kendall_tau([1, 2, 3.0])
    with pytest.raises(DiagnosticsError):
        afp("123")
    with pytest.raises(DiagnosticsError):
        afp([])


def test_the_metric_is_named_average_finalization_parallelism():
    """`grep -ic 'forward progress'` over the archived PDF returns 0. The plan called it "average
    forward progress"; that phrase names nothing in the source, and §9's own warning is the reason
    the full name is a constant rather than a comment."""
    assert AFP_FULL_NAME == "Average Finalization Parallelism"


# ── glob sizes — the `k` in `m^(1−k)` ────────────────────────────────────────────────────────────

def test_glob_sizes_is_n_singletons_for_autoregressive_decoding():
    """c = (1,2,3,4): every step finalizes one token, so four globs of size 1 and max_glob = 1 —
    the regime where `m^(1−k)` is `m^0` at every commit and superposition costs nothing."""
    assert glob_sizes((1, 2, 3, 4)) == [1, 1, 1, 1]
    assert max_glob((1, 2, 3, 4)) == 1


def test_glob_sizes_is_one_glob_of_n_for_a_fully_parallel_decoder():
    """c = (1,1,1,1): one glob of size 4 — the case τ-a reports as 0 and AFP as n, neither of
    which says "size-4 glob". This is the vector the function exists for."""
    assert glob_sizes((1, 1, 1, 1)) == [4]
    assert max_glob((1, 1, 1, 1)) == 4


def test_glob_sizes_on_a_mixed_order_are_sorted_descending():
    """c = (1,1,5,5,5): steps {1, 5} finalize 2 and 3 tokens. Sorted descending: [3, 2].

    Same vector as the AFP effective-steps test: AFP = 5/2 = 2.5 is the MEAN of these sizes, and
    the mean cannot tell [3, 2] from a hypothetical [4, 1] — which is why the list is the output
    rather than a summary of it.
    """
    assert glob_sizes((1, 1, 5, 5, 5)) == [3, 2]
    assert max_glob((1, 1, 5, 5, 5)) == 3


def test_glob_sizes_on_the_hand_worked_order():
    """TIED_ORDER = (2,1,3,3): step 1 → {token 1}, step 2 → {token 0}, step 3 → {tokens 2,3}.
    Sizes [2, 1, 1]; their sum is n = 4, their count is T_eff = 3, their mean is AFP = 4/3."""
    sizes = glob_sizes(TIED_ORDER)
    assert sizes == [2, 1, 1]
    assert sum(sizes) == len(TIED_ORDER)
    assert len(sizes) == effective_steps(TIED_ORDER)
    assert sum(sizes) / len(sizes) == pytest.approx(afp(TIED_ORDER))


def test_glob_sizes_shares_the_validation_of_the_other_step_metrics():
    """min_len = 1 like `afp` (a single token is one glob of size 1), and the same int-only rule —
    a float tie is a rounding accident, and a glob IS a set of ties."""
    assert glob_sizes((7,)) == [1]
    assert max_glob((7,)) == 1
    with pytest.raises(DiagnosticsError):
        glob_sizes([])
    with pytest.raises(DiagnosticsError, match="EQUALITY"):
        glob_sizes([1.0, 1.0, 2.0])
    with pytest.raises(DiagnosticsError):
        max_glob("123")


# ── the schedule -> c_i conversion ───────────────────────────────────────────────────────────────

def test_a_step_that_finalizes_nothing_contributes_no_effective_step():
    """Schedule: step 1 finalizes {0,2}, step 2 finalizes nothing, step 3 finalizes {1}.

    c = (1, 3, 1). T_eff = |{1,3}| = 2 even though the sampler ran 3 steps, so AFP = 3/2 = 1.5.
    This is (6)'s `T_eff <= T` made concrete, and the reason the empty step is legal input.
    """
    steps = finalization_steps_from_schedule([(0, 2), (), (1,)], n=3)
    assert steps == [1, 3, 1]
    assert effective_steps(steps) == 2
    assert afp(steps) == 1.5


def test_a_position_finalized_twice_is_refused():
    """Remasking (`wang2025remdm`, C3's sampler) has no definition under (6)/(7): `c_i` is *the*
    step at which token i is finalized. Silently keeping the last one would understate AFP."""
    with pytest.raises(DiagnosticsError, match="finalized at both"):
        finalization_steps_from_schedule([(0, 1), (1,)], n=2)


def test_a_position_never_finalized_is_refused():
    """A partially decoded sequence has a different n than the caller thinks, and n is the
    numerator of (6)."""
    with pytest.raises(DiagnosticsError, match="never finalized"):
        finalization_steps_from_schedule([(0,)], n=3)
    with pytest.raises(DiagnosticsError, match="outside"):
        finalization_steps_from_schedule([(0, 5)], n=3)


# ── premise utilisation (§9) ─────────────────────────────────────────────────────────────────────

def test_premise_precision_and_recall_on_a_hand_computed_selection():
    """Gold {a, b, c}; the model pointed at {b, c, d}. Intersection {b, c}.

    precision = 2/3, recall = 2/3, F1 = 2·(2/3)(2/3)/(4/3) = 2/3.
    """
    prf = premise_prf({"b", "c", "d"}, {"a", "b", "c"})
    assert (prf.n_pred, prf.n_gold, prf.n_correct) == (3, 3, 2)
    assert prf.precision == pytest.approx(2 / 3)
    assert prf.recall == pytest.approx(2 / 3)
    assert prf.f1 == pytest.approx(2 / 3)


def test_pointer_emissions_are_counted_as_a_set_not_as_occurrences():
    """§5.3 emits one pointer per OCCURRENCE, and a lemma cited three times is one premise
    selected. Counting occurrences would make a proof that repeats one lemma look more precise
    than one that uses two."""
    prf = premise_prf(["a", "a", "a", "b"], ["a", "b"])
    assert (prf.n_pred, prf.n_gold, prf.n_correct) == (2, 2, 2)
    assert prf.precision == 1.0 and prf.recall == 1.0


def test_precision_is_undefined_rather_than_one_when_nothing_was_emitted():
    """The "vacuously precise" convention scores a model that never points at anything at
    precision 1.0 — which is exactly R2's detection signature, "near-100% premise precision with
    low pass@1". A model that selects nothing must not be able to produce it."""
    prf = premise_prf([], ["a", "b"])
    assert prf.precision is None
    assert prf.recall == 0.0
    assert prf.f1 is None


def test_recall_is_undefined_for_a_zero_dependency_target():
    """25.8% of mathlib targets cite nothing (§3.1 [m]), so this is a quarter of the corpus and
    not a corner. Imputing 1.0 there would inflate the reported recall by that share."""
    prf = premise_prf(["a"], [])
    assert prf.recall is None
    assert prf.precision == 0.0


def test_a_prf_row_cannot_claim_more_matches_than_either_set_holds():
    with pytest.raises(DiagnosticsError):
        PremisePRF(n_pred=2, n_gold=3, n_correct=3)
    with pytest.raises(DiagnosticsError):
        PremisePRF(n_pred=-1, n_gold=0, n_correct=0)


def test_the_micro_average_sums_counts_rather_than_averaging_ratios():
    """Two examples: (pred 1, gold 1, hit 1) and (pred 9, gold 1, hit 0).

    micro precision = 1/10 = 0.1. The macro average of the per-example precisions is
    (1.0 + 0.0)/2 = 0.5 — five times larger, from the same two rows. §9 reports the first.
    """
    rows = [PremisePRF(1, 1, 1), PremisePRF(9, 1, 0)]
    agg = micro_average(rows)
    assert (agg.n_pred, agg.n_gold, agg.n_correct) == (10, 2, 1)
    assert agg.precision == pytest.approx(0.1)
    macro = sum(r.precision for r in rows) / len(rows)     # type: ignore[misc]
    assert macro == pytest.approx(0.5)


@pytest.mark.cpu_int
def test_premise_precision_and_recall_over_the_committed_gold_dependency_sets(repo, fixture_sha):
    """The metric against the 200 real dep sets S15's oracle will score — 573 dependencies, of
    which 59 targets have none.

    556 until [S15]. The DRAW is unchanged and now pinned by name (`gold-fixtures --names-from`);
    the +17 is the extraction's own additive delta — `TermInfo` ranges snapped to the lexer's atoms
    and `open` targets resolved relative to the enclosing namespace both RECOVER citations the
    older rules dropped, and neither loses one.

    Three arms, each a property the metric must have and none of them a threshold:
      * predicting exactly the gold set is 1.0/1.0 micro;
      * dropping one dependency per non-empty target costs recall and leaves precision at 1.0;
      * adding one non-gold name per target costs precision and leaves recall at 1.0.
    The macro/micro divergence is measured on the same rows rather than argued: recall is
    undefined for 59 of the 200, so a macro average has to drop or impute 29.5% of the corpus.
    """
    fx = Path(repo) / "tests" / "fixtures" / "gold_oracle.jsonl"
    fixture_sha(fx)
    rows = [json.loads(ln) for ln in fx.read_text(encoding="utf-8").splitlines() if ln.strip()]
    gold = [list(r["deps"]) for r in rows]
    assert len(gold) == 200
    assert sum(len(g) for g in gold) == 573
    assert sum(1 for g in gold if not g) == 59

    perfect = micro_average(premise_prf(g, g) for g in gold)
    assert perfect.n_correct == perfect.n_gold == perfect.n_pred == 573
    assert perfect.precision == 1.0 and perfect.recall == 1.0

    dropped = micro_average(premise_prf(g[:-1], g) for g in gold)
    assert dropped.precision == 1.0, "dropping a true premise cannot make a selection imprecise"
    assert dropped.recall == pytest.approx((573 - 141) / 573), "one lost per non-empty target"

    padded = micro_average(premise_prf([*g, "scmd_not_a_premise"], g) for g in gold)
    assert padded.recall == 1.0, "adding a name cannot lose a true one"
    assert padded.precision == pytest.approx(573 / (573 + 200))

    undefined = [g for g in gold if premise_prf(g, g).recall is None]
    assert len(undefined) == 59, "macro-averaging recall must drop or impute 29.5% of these rows"
