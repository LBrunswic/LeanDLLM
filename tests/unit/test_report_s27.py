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


# ── the 100-epoch rungs share one emitter; their producers are pinned the same way ───────────────
def _ladder_gate(stage):
    return tomllib.load(open(REPO / "config" / "gates.toml", "rb"))[stage]


def _ladder_detail(cid="9831f3a0501bc66a", gold=0.0059):
    per_target = {f"d{i}": [i % 4 == 0] * 256 for i in range(200)}
    return {"host": "node1",
            "run": {"run_id": "rung", "n_steps": 263800, "corpus_id": cid, "tokenizer_id": "x",
                    "ptr_gold_mean": gold, "loss_start": 0.5, "loss_end": 0.2,
                    "rate": {"epochs_per_day": 72.6, "n_epochs": 99, "elapsed_s": 1.0,
                             "first_epoch": 1, "last_epoch": 99, "steps_per_epoch": 2638,
                             "dropped_short": []},
                    "peak_vram_gb": 10.84,
                    "r9": {"pred": gold, "pred_mean": gold, "gold": gold, "n_rows": 263800}},
            "gold_control": {"pass_at_1": 0.915, "n_verified": 366, "n_candidates": 400},
            "sibling_identity": {"fields_mismatch": 0, "fields_equal": 802336,
                                 "fields_prefix": 13068, "n_common_decls": 192829,
                                 "shard_a": "corpus_v2ref", "shard_b": "corpus_v2_ms32k",
                                 "host": "node1"},
            "passk": {"baseline": per_target, "C1_quota_over_eligible": per_target},
            "passk_conflicts": 0}


def test_every_required_s28_and_s29_measurement_has_the_emitter():
    """WR-91's line, held for both 100-epoch rungs by the shared `ladder_measurements`."""
    from scmd.report.ladder import ladder_measurements

    for stage, cid in (("S28", "9831f3a0501bc66a"), ("S29", "37a4dffa1fb8eb4e")):
        block = _ladder_gate(stage)
        rows = ladder_measurements(_ladder_detail(cid=cid), block["thresholds"], stage)
        keys = {r["key"] for r in rows}
        missing = [k for k in block["required_measurements"] if k not in keys]
        assert not missing, f"{stage}: required keys with no producer: {missing}"


def test_s28_gates_the_reproduction_band_and_s29_does_not():
    """The deliberate asymmetry: a control that does not reproduce is a red row; the first
    corrected main run has no honest prior and its pass@k is recorded, not barred."""
    from scmd.report.ladder import ladder_measurements

    d = _ladder_detail()          # per-target 1-in-4 solve -> pass@128 ~= 0.25, inside S28's band
    rows28 = {r["key"]: r for r in ladder_measurements(d, _ladder_gate("S28")["thresholds"], "S28")}
    assert rows28["eval.pass128_file"]["verdict"] == "pass"
    assert rows28["eval.pass128_file"]["tol"] == "in"
    # a collapse to zero fails the S28 band...
    d0 = _ladder_detail()
    d0["passk"] = {"baseline": {f"d{i}": [False] * 256 for i in range(200)}}
    rows0 = {r["key"]: r for r in ladder_measurements(d0, _ladder_gate("S28")["thresholds"], "S28")}
    assert rows0["eval.pass128_file"]["verdict"] == "fail"
    # ...and the same collapse under S29 is a recorded number, not a red row
    d9 = _ladder_detail(cid="37a4dffa1fb8eb4e")
    d9["passk"] = {"baseline": {f"d{i}": [False] * 256 for i in range(200)}}
    rows9 = {r["key"]: r for r in ladder_measurements(d9, _ladder_gate("S29")["thresholds"], "S29")}
    assert rows9["eval.pass128_file"]["verdict"] == "pass"


def test_the_rungs_refuse_the_wrong_shard_and_a_pointer_blind_run():
    from scmd.report.ladder import ladder_measurements

    d = _ladder_detail(cid="9831f3a0501bc66a")     # corpus_v2 under S29 = the s18 re-run
    rows = {r["key"]: r for r in ladder_measurements(d, _ladder_gate("S29")["thresholds"], "S29")}
    assert rows["run.corpus_is_pinned"]["verdict"] == "fail"
    b = _ladder_detail(cid="37a4dffa1fb8eb4e", gold=0.0)
    b["run"]["r9"] = {"pred": 2e-5, "pred_mean": 2e-5, "gold": 0.0, "n_rows": 263800}
    rows_b = {r["key"]: r for r in ladder_measurements(b, _ladder_gate("S29")["thresholds"], "S29")}
    assert rows_b["run.ptr_frac_gold"]["verdict"] == "fail"
    assert rows_b["run.ptr_frac_pred"]["verdict"] == "fail"


def test_a_shrunken_screen_fails_the_protocol_row_instead_of_passing_quietly():
    """Review addition 2026-08-17: draws and target count are pinned in the thresholds, and until
    this row nothing consumed them — a 64-draw screen would have emitted clean report-only pass@k.
    Added before either side's verdict shards existed (the queue's argv already fixes 256 x 200)."""
    d = _healthy_detail()
    ok = {r["key"]: r["verdict"] for r in s27_measurements(d, _gate())}
    assert ok["eval.screen_protocol_pilot"] == "pass"
    d["passk"]["main"] = {"baseline": {f"d{i}": [True] * 64 for i in range(200)}}   # 64 draws
    v = {r["key"]: r["verdict"] for r in s27_measurements(d, _gate())}
    assert v["eval.screen_protocol_main"] == "fail"
    d["passk"]["main"] = {"baseline": {f"d{i}": [True] * 256 for i in range(120)}}  # 120 targets
    v2 = {r["key"]: r["verdict"] for r in s27_measurements(d, _gate())}
    assert v2["eval.screen_protocol_main"] == "fail"


def test_s29_gates_the_sibling_identity_and_a_mismatch_is_red():
    """Review addition 2026-08-17: the corpus leg's own row. Measured once already — 815,404
    fields, 0 mismatched against the same-code control — and gated so a rebuilt sibling cannot
    drift silently before the 3.9-day spend."""
    from scmd.report.ladder import ladder_measurements

    d = _ladder_detail(cid="37a4dffa1fb8eb4e")
    rows = {r["key"]: r for r in ladder_measurements(d, _ladder_gate("S29")["thresholds"], "S29")}
    assert rows["shard.sibling_text_identity"]["verdict"] == "pass"
    d["sibling_identity"]["fields_mismatch"] = 3
    bad = {r["key"]: r for r in ladder_measurements(d, _ladder_gate("S29")["thresholds"], "S29")}
    assert bad["shard.sibling_text_identity"]["verdict"] == "fail"
    # and S28 never emits it — the pilot rung trains on corpus_v2 itself
    r28 = {r["key"] for r in ladder_measurements(_ladder_detail(), _ladder_gate("S28")["thresholds"], "S28")}
    assert "shard.sibling_text_identity" not in r28
