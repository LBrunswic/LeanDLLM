"""`arm_detail` against a real metric store: the SQL, and the reuse of `r8_baseline`.

`test_report_s16.py` covers the arithmetic on a synthetic `detail` dict. This covers the half that
dict cannot: that the four quantities are actually READ OUT of `step_metric`, that the epoch
grouping matches what a run writes, and — the one that matters most — that `run.grad_norm_settled`
comes from the same call the grad-norm chart's band is drawn from rather than from a second
implementation that could disagree with it.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.report.queries import StoreView
from scmd.report.s16 import arm_detail, s16_measurements
from scmd.train.metrics import MetricStore, synthetic_run


@pytest.fixture()
def store_view(tmp_path: Path):
    db, runs = tmp_path / "m.sqlite3", tmp_path / "runs"
    store = MetricStore(db, runs_root=runs)
    try:
        synthetic_run(store, run_id="smoke", n_steps=900, eval_every=300)
    finally:
        store.close()
    v = StoreView(db, runs_root=runs)
    try:
        yield v
    finally:
        v.close()


def test_the_four_store_derived_quantities_are_read_from_the_rows(store_view):
    d = arm_detail(store_view, "smoke")
    assert d["run_id"] == "smoke"
    assert d["n_steps"] == 900
    assert d["n_epochs_seen"] >= 2
    assert d["peak_vram_gb"] is not None and d["peak_vram_gb"] > 0
    assert d["r8"]["baseline"] is not None and d["r8"]["ratio"] is not None
    assert d["r9"]["pred"] is not None, "the synthetic fixture writes `ptr_frac_pred`"


def test_grad_norm_settled_is_the_number_the_chart_band_is_drawn_from(store_view):
    """Not "close to" and not "recomputed the same way" — the SAME call.

    `r8_baseline`'s own docstring gives the reason: if the line on the grad-norm chart and the
    number in the risk table came from two computations, a reader would have no way to tell which
    one the kill criterion is actually read from. A third copy for the stage row would restore
    exactly that problem, so this asserts identity rather than agreement.
    """
    series = store_view.series_pack("smoke")
    baseline, worst, ratio_max, window = store_view.r8_baseline(series)
    d = arm_detail(store_view, "smoke")
    assert (d["r8"]["baseline"], d["r8"]["worst"]) == (baseline, worst)
    assert d["r8"]["ratio_max"] == ratio_max and d["r8"]["window"] == window
    assert d["r8"]["ratio"] == pytest.approx(worst / baseline)


def test_peak_vram_is_the_high_water_mark_over_the_whole_run_not_the_last_step(store_view):
    """`scmd/train/run.py` never calls `reset_peak_memory_stats`, deliberately: §5.4's peak VRAM is
    a property of the run and the peak often falls outside a step. The row must therefore be a MAX
    over every logged step, and a last-value read would silently under-report it."""
    rows = store_view.conn.execute(
        "SELECT vram_peak_gb FROM step_metric WHERE run_id='smoke' ORDER BY step").fetchall()
    vals = [r[0] for r in rows if r[0] is not None]
    d = arm_detail(store_view, "smoke")
    assert d["peak_vram_gb"] == pytest.approx(max(vals))
    assert max(vals) >= vals[-1]


def test_a_run_with_a_resume_gap_still_groups_by_epoch(store_view):
    """A crash and a resume leave a gap in `step`. The epoch grouping must survive it — the rate is
    taken over complete epochs, and a gap makes an epoch INCOMPLETE rather than absent."""
    d = arm_detail(store_view, "smoke")
    epochs = store_view.conn.execute(
        "SELECT COUNT(DISTINCT epoch) FROM step_metric WHERE run_id='smoke'").fetchone()[0]
    assert d["n_epochs_seen"] == epochs


def test_an_unknown_run_id_yields_no_rows_rather_than_a_crash_or_a_zero(store_view, gates):
    """The stage must render INCOMPLETE naming the absent keys, not RED on fabricated zeros."""
    d = arm_detail(store_view, "no-such-run")
    assert d["n_steps"] == 0 and d["peak_vram_gb"] is None and d["rate"] is None
    rows = s16_measurements({"host": "h", "scmd": d}, gates["S16"]["thresholds"])
    assert not (({r["key"] for r in rows}) & set(gates["S16"]["required_measurements"]))
