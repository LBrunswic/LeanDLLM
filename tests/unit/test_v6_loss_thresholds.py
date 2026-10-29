"""`tools/measure/v6_loss_thresholds.py`'s statistic, pure: the consecutive-read relative change
is taken only between reads one cadence apart, the window is the last fraction of the run by step,
and a threshold stands at >= k sd. `unit` tier: no `$data_root`."""
from __future__ import annotations

import json
import math

import pytest

from tools.measure import v6_loss_thresholds as T


def test_rel_changes_skips_pairs_that_are_not_one_cadence_apart():
    # epochs 14, 15, 16, 50, 85, 86 at 10 steps/epoch: the 16->50 and 50->85 jumps are not reads
    s = [(140, 1.0), (150, 1.01), (160, 1.0), (500, 0.9), (850, 0.8), (860, 0.81)]
    ch, dropped = T.rel_changes(s)
    assert dropped == 2
    assert ch == pytest.approx([1.0, -100 * 0.01 / 1.01, 1.25])
    assert T.rel_changes([(1, 2.0)]) == ([], 0)
    with pytest.raises(ValueError):
        T.rel_changes([(1, 0.0), (2, 1.0)])


def test_the_window_is_the_last_fraction_of_the_run_by_step():
    s = [(i * 10, 1.0) for i in range(1, 11)]
    assert [x for x, _ in T.window_of(s, 0.5)] == [50, 60, 70, 80, 90, 100]
    assert [x for x, _ in T.window_of(s, 1.0)] == [x for x, _ in s]
    assert [x for x, _ in T.window_of(s, 0.5, end_step=200)] == [100]
    assert T.window_of([], 0.5) == []


def test_stats_and_the_five_sd_rule():
    st = T.stats_of([0.1, -0.1, 0.3, -0.3])
    assert st["n_changes"] == 4 and st["mean_pct"] == 0.0
    assert st["sd_pct"] == pytest.approx(math.sqrt((0.01 + 0.01 + 0.09 + 0.09) / 3))
    assert st["max_up_pct"] == 0.3 and st["max_down_pct"] == -0.3 and st["abs_max_pct"] == 0.3
    v = T.verdicts(0.12, [0.5, 1.0], 5.0)
    assert v["0.5"]["stands"] is False and v["0.5"]["ratio_sd"] == pytest.approx(0.5 / 0.12)
    assert v["0.5"]["would_need_pct"] == pytest.approx(0.60)       # 5 x 0.12 = 0.60
    assert v["1"]["stands"] is True and v["1"]["would_need_pct"] is None
    assert T.verdicts(float("nan"), [0.5], 5.0)["0.5"]["stands"] is None
    assert T.stats_of([]) == {"n_changes": 0}
    one = T.stats_of([0.2])
    assert one["n_changes"] == 1 and one["sd_pct"] != one["sd_pct"]       # nan: no sd of one change


def test_analyse_and_the_readers_on_synthetic_files(tmp_path):
    offline = {"format": "scmd-v5e-heldout/1", "points": {
        str(e): {"epoch": e, "step": e * 10, "loss": 1.0 - 0.001 * e} for e in (1, 2, 50, 85, 86, 87, 88)}}
    (tmp_path / "h.json").write_text(json.dumps(offline))
    inloop = {"format": "scmd-inloop-score/1", "steps_per_epoch": 10, "design_sha": "x", "checkpoints": {
        str(s): {"rows": {"heldout_loss": 0.5, "heldout_content_loss": 1.0 + 0.01 * i,
                          "heldout_content_loss/init": 2.0, "heldout_ptr_top1_t1": 0.3}}
        for i, s in enumerate((960, 970, 980, 990, 1000))}}
    (tmp_path / "i.json").write_text(json.dumps(inloop))
    h = T.read_heldout_file(tmp_path / "h.json")
    a = T.analyse(h["heldout_loss"], window=0.5, thresholds=[0.5, 1.0], multiple=5.0)
    assert a["n_reads_in_window"] == 5 and a["n_pairs_not_one_cadence_apart"] == 1
    assert a["n_changes"] == 3
    keys = T.read_inloop_file(tmp_path / "i.json", ["heldout_loss", "heldout_content_loss"])
    assert set(keys) == {"heldout_loss", "heldout_content_loss", "heldout_content_loss/init"}
    c = T.analyse(keys["heldout_content_loss"], window=0.5, thresholds=[0.5, 1.0], multiple=5.0)
    assert c["n_changes"] == 4 and c["max_up_pct"] == pytest.approx(1.0, abs=0.02)
    u = T.analyse(keys["heldout_loss"], window=0.5, thresholds=[0.5], multiple=5.0)
    assert u["sd_pct"] == 0.0 and u["thresholds"]["0.5"]["stands"] is None
    store = tmp_path / "metrics.jsonl"
    store.write_text("".join(json.dumps({"kind": "step", "step": s, "epoch": (s - 1) // 10,
                                         "loss": 1.0 / s}) + "\n" for s in range(1, 31))
                     + '{"kind":"run","step":0}\n{"torn')
    st = T.read_store_jsonl(store)
    assert list(st) == ["train_loss_epoch_mean"] and [x for x, _ in st["train_loss_epoch_mean"]] == [10, 20, 30]
    table = T.markdown_table([{"source": "i.json", "key": "heldout_content_loss", "analysis": c}],
                             [0.5, 1.0], 5.0)
    assert "`heldout_content_loss`" in table and "(stands)" in table and "4 changes" in table
