"""`[S27]` — the GAP-RUNS-016 correction ladder's smoke-pair emitter.

The stage's whole point is to be failable cheaply, so the tests here are mostly REFUSALS: a
pointer-blind side, a mis-decoded gold-control, a smoke on the wrong shard — each must land a red
row, because each is the s18 defect arriving through the door this rung watches.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

from scmd.report.s27 import SIDES, s27_measurements  # noqa: E402


def _gate() -> dict:
    return tomllib.load(open(REPO / "config" / "gates.toml", "rb"))["S27"]["thresholds"]


def _required() -> list[str]:
    return tomllib.load(open(REPO / "config" / "gates.toml", "rb"))["S27"]["required_measurements"]


def _healthy_detail() -> dict:
    """A pair the stage should call green: both sides read their labels, decode their gold."""
    per_target = {f"d{i}": [i % 3 == 0] * 256 for i in range(200)}
    d: dict = {"host": "node1", "gold_control": {}, "passk": {}, "passk_conflicts": {}}
    for side, cid, gold in (("pilot", "9831f3a0501bc66a", 0.0059),
                            ("main", "37a4dffa1fb8eb4e", 0.00577)):
        d[side] = {"run_id": f"s27-{side}-smoke", "n_steps": 3125, "corpus_id": cid,
                   "tokenizer_id": "x", "ptr_gold_mean": gold, "loss_start": 0.45,
                   "loss_end": 0.25, "r9": {"pred": gold * 0.9, "pred_mean": gold * 0.9,
                                            "gold": gold, "n_rows": 3125}}
        d["gold_control"][side] = {"pass_at_1": 0.915, "n_verified": 183, "n_candidates": 200}
        d["passk"][side] = {"baseline": per_target}
        d["passk_conflicts"][side] = 0
    return d


def test_every_required_s27_measurement_has_the_emitter():
    """WR-91's lesson as a test: every key `[S27].required_measurements` declares is emitted by
    `s27_measurements` from a complete campaign — declare a producer or do not declare the row.
    (`eval.pass1_file_*` / `eval.pass128_file_*` ride beside the required pass@32 keys.)"""
    rows = s27_measurements(_healthy_detail(), _gate())
    keys = {r["key"] for r in rows}
    missing = [k for k in _required() if k not in keys]
    assert not missing, f"required keys with no producer: {missing}"


def test_a_healthy_pair_is_green_on_every_gated_row():
    rows = s27_measurements(_healthy_detail(), _gate())
    bad = [r for r in rows if r["verdict"] == "fail"]
    assert not bad, [r["key"] for r in bad]


def test_a_pointer_blind_main_side_fails_its_gold_band_and_its_r9_fallback():
    """The s18 signature: `ptr_frac_gold` 0.0 and `ptr_frac_pred` 2e-5. Both rows must go red —
    the gold row against its shard band, the pred row against [S9]'s init fallback."""
    d = _healthy_detail()
    d["main"]["ptr_gold_mean"] = 0.0
    d["main"]["r9"] = {"pred": 2e-5, "pred_mean": 2e-5, "gold": 0.0, "n_rows": 3125}
    verdicts = {r["key"]: r["verdict"] for r in s27_measurements(d, _gate())}
    assert verdicts["run.ptr_frac_gold_main"] == "fail"
    assert verdicts["run.ptr_frac_pred_main"] == "fail"
    assert verdicts["run.ptr_frac_gold_pilot"] == "pass"      # the control stays green


def test_a_mis_decoded_gold_control_fails_at_the_s18_figure():
    """0.30 is what the mis-paired decode actually measured on 2026-08-16 — it must be red here."""
    d = _healthy_detail()
    d["gold_control"]["main"]["pass_at_1"] = 0.30
    verdicts = {r["key"]: r["verdict"] for r in s27_measurements(d, _gate())}
    assert verdicts["eval.gold_control_main"] == "fail"


def test_a_main_smoke_on_corpus_v2_is_the_defect_rerun_and_fails_the_pin():
    d = _healthy_detail()
    d["main"]["corpus_id"] = "9831f3a0501bc66a" + "0" * 48    # corpus_v2 under the main tier
    verdicts = {r["key"]: r["verdict"] for r in s27_measurements(d, _gate())}
    assert verdicts["run.corpus_is_pinned_main"] == "fail"


def test_an_absent_side_drops_its_rows_rather_than_inventing_them():
    d = _healthy_detail()
    del d["main"]
    d["gold_control"].pop("main")
    d["passk"].pop("main")
    keys = {r["key"] for r in s27_measurements(d, _gate())}
    assert not any(k.endswith("_main") for k in keys)
    assert "run.ptr_frac_gold_pilot" in keys                  # the present side still emits


def test_the_sides_are_exactly_the_ladder_rungs():
    assert SIDES == ("pilot", "main")
