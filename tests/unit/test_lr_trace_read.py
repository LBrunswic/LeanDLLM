"""`lr_trace_read.py`: the catapult statistics, and the three reader defects they were built after.

Every figure in `doc/p17-catapult.md` §4b came out of a throwaway script before this module existed,
and amendment 13's two corrections were both properties of that script rather than of the data —
a step bound taken from a five-branch sample that silently picked one of two available statistics,
and a pooled count that double-counted initial conditions shared between two output directories.
These tests pin the reader against both, plus the window the metric is defined on.

Pure JSON, no torch, no GPU: this runs in the `unit` tier on any host.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
spec = importlib.util.spec_from_file_location("lrt", REPO / "tools" / "measure" / "lr_trace_read.py")
lrt = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lrt)


def _rec(mult=20.0, replica=0, lr=3.3324e-3, trace=None, cols=4, seed=None):
    rec = {"mult": mult, "replica": replica, "lr": lr, "seed": seed,
           "trace": trace if trace is not None else [[i, 0.5, 0.2, 0.0] for i in range(1, 61)]}
    rec["trace_cols"] = (["step", "loss", "grad_norm_preclip", "clipped"]
                         + (["update_norm"] if cols == 5 else []))
    return rec


# ── the window is part of the metric ─────────────────────────────────────────────────────────────

def test_the_peak_is_taken_inside_the_window_and_a_later_spike_is_not_the_catapult():
    """Amendment 9: the metric is the first 50 steps. Searched over a full trace, a low multiplier
    reads the noisiest step of a flat run and the ladder appears not to reproduce."""
    tr = [[i, 0.5, 0.2, 0.0] for i in range(1, 61)]
    tr[54] = [55, 9.0, 0.2, 0.0]                      # a spike AFTER the window
    assert lrt.peak(_rec(trace=tr)) == 0.5
    assert lrt.peak(_rec(trace=tr), window=None) == 9.0


def test_a_catapult_inside_the_window_is_reported_by_both_step_statistics():
    tr = [[i, 0.5, 0.2, 0.0] for i in range(1, 61)]
    tr[8] = [9, 3.0, 0.2, 0.0]                        # crosses here
    tr[19] = [20, 7.0, 0.2, 0.0]                      # peaks here
    assert lrt.fired_at(_rec(trace=tr)) == {"crossed": 9, "peaked": 20}


def test_a_clean_branch_reports_neither_step_rather_than_a_misleading_argmax():
    """The defect this pins: a reader returning argmax unconditionally gives every clean branch a
    'firing step', which is how a five-branch sample produced a bound for the wrong quantity."""
    assert lrt.fired_at(_rec()) == {"crossed": None, "peaked": None}


# ── an initial condition is not a file ───────────────────────────────────────────────────────────

def test_the_same_cell_in_two_directories_is_one_initial_condition_not_two_replicas():
    """Amendment 13: (seed, replica) fixes the data order and mask stream independently of m, so
    Phase 0d's and Phase 0e's m=20 r0 are the same draw measured twice. Counting them as two
    replicas overstates n and, at m=20, changed a reported incidence."""
    a = _rec(replica=0, trace=[[1, 0.9, 0.2, 0.0]])
    b = _rec(replica=0, trace=[[1, 0.96, 0.2, 0.0]])   # same draw, nondeterminism apart
    c = _rec(replica=1, trace=[[1, 5.4, 0.2, 0.0]])
    inc = lrt.incidence([a, b, c], threshold=2.0, window=50)
    cell = inc[round(3.3324e-3, 9)]
    assert cell["n"] == 2 and cell["n_records"] == 3
    assert cell["repeats"] == {0: 2, 1: 1}
    assert cell["fired"] == 1


def test_a_differing_multiplier_is_a_different_draw_even_at_the_same_replica_index():
    inc = lrt.incidence([_rec(mult=20.0, lr=3.3e-3, replica=0),
                         _rec(mult=28.0, lr=4.6e-3, replica=0)], window=50)
    assert [v["n"] for v in inc.values()] == [1, 1]


# ── the update-norm column ───────────────────────────────────────────────────────────────────────

def test_a_four_column_record_is_silent_on_the_update_norm_rather_than_wrong():
    """Phase 0e-b ran from a stale worktree and produced width-4 traces. The reader must say the
    column is absent; inventing a value from trace[3] (`clipped`) would read as a measurement."""
    assert lrt.has_update_norm(_rec(cols=4)) is False
    assert lrt.update_norm(_rec(cols=4)) is None


def test_the_update_norm_is_reported_both_raw_and_divided_by_eta():
    """‖Δθ‖/η is the quantity row 3 turns on: flat across multipliers means AdamW's per-coordinate
    normalisation bounds the update, so the divergent phase is unreachable by construction."""
    tr = [[i, 0.5, 0.2, 0.0, 0.001 * i] for i in range(1, 11)]     # max 0.010, median 0.0055
    u = lrt.update_norm(_rec(lr=2e-3, trace=tr, cols=5))
    assert u["max"] == pytest.approx(0.010) and u["max_over_lr"] == pytest.approx(5.0)
    # 0.0055, not 0.006: this assertion originally read 0.006 and so PINNED the upper-median bug
    # rather than catching it. A test written against the implementation cannot detect the
    # implementation's choice of quantity — which is why the even-length case is its own test below.
    assert u["median"] == pytest.approx(0.0055) and u["median_over_lr"] == pytest.approx(2.75)


def test_a_record_claiming_the_column_but_missing_it_in_a_row_is_refused():
    """`trace_cols` is metadata and can outlive the rows it describes across a code change."""
    rec = _rec(cols=5, trace=[[1, 0.5, 0.2, 0.0, 0.01], [2, 0.5, 0.2, 0.0]])
    assert lrt.has_update_norm(rec) is False


# ── the bimodality statistic ─────────────────────────────────────────────────────────────────────

def test_the_largest_gap_is_the_widest_multiplicative_one_not_the_widest_absolute_one():
    """The doc quotes 3.11x between 1.269 and 3.943 as why an incidence beats a mean. On absolute
    differences the answer would be some pair in the thousands and would say nothing."""
    peaks = [0.37, 0.51, 0.72, 0.98, 1.269, 3.943, 5.2, 12.56, 25.09, 55.17, 129.7, 368.6, 922.8]
    ratio, lo, hi = lrt.largest_gap(peaks)
    assert (lo, hi) == (1.269, 3.943), "the empty band is between the clean and catapulted modes"
    assert ratio == 3.943 / 1.269
    # and it is genuinely a maximum, not an artifact of a sparse tail: every other adjacent ratio
    # in this ladder is smaller, which is what makes the band evidence of two modes.
    assert all(peaks[i + 1] / peaks[i] <= ratio for i in range(len(peaks) - 1))


def test_the_gap_needs_two_branches_and_returns_none_below_that():
    assert lrt.largest_gap([1.0]) is None


# ── loading ──────────────────────────────────────────────────────────────────────────────────────

def test_a_truncated_record_is_skipped_rather_than_aborting_the_read(tmp_path):
    (tmp_path / "m20_r0.json").write_text(json.dumps(_rec()), encoding="utf-8")
    (tmp_path / "m20_r1.json").write_text('{"mult": 20, "trace": [[1,', encoding="utf-8")
    assert len(lrt.load_dirs([tmp_path])) == 1


def test_a_record_without_a_trace_is_not_loaded(tmp_path):
    rec = _rec(); rec["trace"] = None
    (tmp_path / "m20_r0.json").write_text(json.dumps(rec), encoding="utf-8")
    assert lrt.load_dirs([tmp_path]) == []


# ── the repeat spread (amendment 15, report-only beside Phase 0h's binary read) ──────────────────

def test_one_measurement_is_not_a_spread_and_is_not_reported_as_unity():
    """The defect this refuses: emitting spread=1.0 for a cell measured once would put every
    un-repeated cell in the 'perfectly deterministic' bucket and swamp the real repeats."""
    assert lrt.repeat_spread([_rec(replica=0, trace=[[1, 0.9, 0.2, 0.0]])]) == {}


def test_a_concordant_cell_still_reports_its_magnitude_spread():
    """m=28 r1's real numbers: both repeats fire, at an identical crossing step, 2.35x apart. The
    binary read calls this a confirmation; the spread is what says how much of one it is."""
    a = _rec(mult=28.0, lr=4.6654e-3, replica=1, trace=[[1, 0.1, 0.2, 0.0], [6, 5.204, 0.2, 0.0]])
    b = _rec(mult=28.0, lr=4.6654e-3, replica=1, trace=[[1, 0.1, 0.2, 0.0], [6, 2.216, 0.2, 0.0]])
    cell = lrt.repeat_spread([a, b])[(None, 1, 28.0)]
    assert cell["concordant"] is True and cell["fired"] == 2
    assert cell["spread"] == pytest.approx(5.204 / 2.216, rel=1e-9)


def test_the_margin_is_the_distance_from_the_threshold_to_the_NEARER_peak():
    """A concordance is worth little when both repeats sit far from the cut and much when one sits
    near it. 2.216 against a threshold of 2.0 is a margin of 1.108 — the concordance is fragile."""
    a = _rec(mult=28.0, replica=1, trace=[[1, 0.1, 0.2, 0.0], [6, 5.204, 0.2, 0.0]])
    b = _rec(mult=28.0, replica=1, trace=[[1, 0.1, 0.2, 0.0], [6, 2.216, 0.2, 0.0]])
    assert lrt.repeat_spread([a, b])[(None, 1, 28.0)]["margin"] == pytest.approx(2.216 / 2.0)


def test_a_discordant_cell_is_flagged_and_is_what_refutes_the_deterministic_reading():
    a = _rec(mult=20.0, replica=3, trace=[[1, 0.1, 0.2, 0.0], [9, 5.418, 0.2, 0.0]])
    b = _rec(mult=20.0, replica=3, trace=[[1, 0.1, 0.2, 0.0], [9, 1.900, 0.2, 0.0]])
    cell = lrt.repeat_spread([a, b])[(None, 3, 20.0)]
    assert cell["concordant"] is False and cell["fired"] == 1


def test_repeats_of_different_replicas_are_different_cells_not_one_pooled_spread():
    a = _rec(replica=0, trace=[[1, 0.9, 0.2, 0.0]])
    b = _rec(replica=0, trace=[[1, 0.96, 0.2, 0.0]])
    c = _rec(replica=1, trace=[[1, 5.4, 0.2, 0.0]])
    d = _rec(replica=1, trace=[[1, 5.5, 0.2, 0.0]])
    out = lrt.repeat_spread([a, b, c, d])
    assert set(out) == {(None, 0, 20.0), (None, 1, 20.0)}
    assert out[(None, 1, 20.0)]["fired"] == 2


def test_the_median_is_the_true_median_not_the_upper_one_on_an_even_window():
    """Section 6's seventh instance, and the first inside the instrument written to prevent it.
    `vals[len//2]` on a sorted even-length list is the UPPER median; over Phase 0g's 50-step windows
    it ran 0.16%-4.58% high. The monotone fall survived either convention, so nothing downstream
    moved — but "median" was a word selecting one of two quantities, in code rather than prose."""
    tr = [[i, 0.5, 0.2, 0.0, v] for i, v in enumerate([1.0, 2.0, 3.0, 10.0], start=1)]
    u = lrt.update_norm(_rec(lr=1.0, trace=tr, cols=5))
    assert u["median"] == pytest.approx(2.5), "true median of (1,2,3,10), not the upper median 3.0"


def test_an_odd_window_is_unaffected_by_the_convention():
    tr = [[i, 0.5, 0.2, 0.0, v] for i, v in enumerate([1.0, 2.0, 30.0], start=1)]
    assert lrt.update_norm(_rec(lr=1.0, trace=tr, cols=5))["median"] == pytest.approx(2.0)
