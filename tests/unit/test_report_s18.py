"""`scmd.report.s18` — `[S18]`'s four rows and the campaign's companions, from a synthetic campaign.

The contract with `tools/scoreboard.py` is the same one `test_report_s16.py` pins: every key
`[S18].required_measurements` names must be EMITTABLE from a complete `detail`, and a quantity the
campaign did not produce must yield NO ROW (INCOMPLETE), never a passing one. Beyond that, the two
things a reader of the S18 report will lean on are asserted here rather than trusted: that
`eval.pass1_file` reads the pre-registered probe sampler (`baseline`) and never C1, and that the
strata rows partition the targets by the committed ambient fixture's names.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.report.s18 import (
    GATED_VARIANT,
    KEY_VARIANT,
    s18_measurements,
    stratum_pass_at_k,
    verdict_counts,
)

REPO = Path(__file__).resolve().parent.parent.parent


@pytest.fixture(scope="module")
def gates():
    import tomllib
    return tomllib.loads((REPO / "config" / "gates.toml").read_text(encoding="utf-8"))


def _gate(gates):
    return gates["S18"]["thresholds"]


def _keys(rows):
    return {r["key"] for r in rows}


def _by(rows, key):
    return next(r for r in rows if r["key"] == key)


def _shard(tmp_path: Path, name: str, rows: list[tuple[str, str, int, bool]]) -> Path:
    p = tmp_path / name
    p.write_text("".join(json.dumps({"variant": v, "decl": d, "draw": i, "verified": ok}) + "\n"
                         for v, d, i, ok in rows), encoding="utf-8")
    return p


def _campaign(tmp_path: Path, n_targets: int = 6, n_draws: int = 40) -> tuple[Path, list[str]]:
    """Six targets: t0..t2 'reachable', t3..t5 the complement. Baseline solves t0 always and t3
    on draw 0 only; C1 solves t0, t1 always and t3, t4 on even draws."""
    names = [f"t{i}" for i in range(n_targets)]
    rows = []
    for d in range(n_draws):
        for nm in names:
            rows.append(("baseline", nm, d, nm == "t0" or (nm == "t3" and d == 0)))
            rows.append((KEY_VARIANT, nm, d, nm in ("t0", "t1") or (nm in ("t3", "t4") and d % 2 == 0)))
    return _shard(tmp_path, "verdicts.jsonl", rows), names


def _detail(tmp_path: Path, **over):
    shard, names = _campaign(tmp_path)
    passk, conflicts = verdict_counts([shard])
    d = {
        "host": "h",
        "scmd": {"run_id": "s18-main150m", "n_steps": 263_800, "peak_vram_gb": 14.206,
                 "rate": {"epochs_per_day": 25.6, "n_epochs": 98, "elapsed_s": 330_000.0,
                          "first_epoch": 1, "last_epoch": 98, "steps_per_epoch": 2638,
                          "dropped_short": [99]},
                 "r9": {"pred": 1.99e-05, "gold": 0.0, "pred_mean": 1.99e-05, "n_rows": 263_800}},
        "passk": {"file": passk, "novel_premises": passk},
        "passk_conflicts": conflicts,
        "strata": {"reachable": names[:3], "source": "synthetic"},
        "pilot": {"file": {"baseline": {"pass_at_1": 0.101387, "pass_at_32": 0.181932,
                                        "provenance": "fixture"}}},
        "heldout": {"terminal": {"step": 263_800, "union": 0.2572, "file": 0.1789,
                                 "novel_premises": 0.3662, "temporal": 0.2263, "n_rows": 24_029},
                    "best": {"step": 131_900, "union": 0.24}, "n_checkpoints": 20,
                    "pilot_terminal_union": 0.22513},
        "gold_control": {"pass_at_1": 1.0, "n_verified": 400, "n_candidates": 400,
                         "n_targets": 200},
    }
    d.update(over)
    return d


# ── the contract with tools/scoreboard.py ────────────────────────────────────────────────────────
def test_every_required_measurement_key_can_be_emitted(gates, tmp_path):
    required = set(gates["S18"]["required_measurements"])
    rows = s18_measurements(_detail(tmp_path), _gate(gates))
    assert required <= _keys(rows), sorted(required - _keys(rows))


def test_a_missing_input_produces_no_row_rather_than_a_passing_one(gates, tmp_path):
    d = _detail(tmp_path)
    d["passk"] = {"file": d["passk"]["file"]}          # novel_premises never drawn
    rows = s18_measurements(d, _gate(gates))
    assert "eval.pass1_file" in _keys(rows) and "eval.pass1_novel_premises" not in _keys(rows)
    bare = s18_measurements({"host": "h", "scmd": {"run_id": "r"}}, _gate(gates))
    assert not (_keys(bare) & set(gates["S18"]["required_measurements"]))
    assert all(r["verdict"] != "fail" for r in bare)


# ── the two gated run-shape rows ─────────────────────────────────────────────────────────────────
def test_the_vram_row_ships_red_against_the_unmoved_pin(gates, tmp_path):
    """GAP-RUNS-015: 14.206 GB against 13.870 — the bar is not moved after the run and the row FAILS."""
    rows = s18_measurements(_detail(tmp_path), _gate(gates))
    v = _by(rows, "run.peak_vram_gb")
    assert v["target"] == pytest.approx(13.870) and v["verdict"] == "fail"
    assert "GAP-RUNS-015" in v["source"]


def test_epochs_per_day_is_two_sided_at_ten_percent(gates, tmp_path):
    want = float(_gate(gates)["epochs_per_day"])
    for factor, ok in ((1.0, "pass"), (1.09, "pass"), (1.11, "fail"), (0.89, "fail")):
        d = _detail(tmp_path)
        d["scmd"]["rate"]["epochs_per_day"] = want * factor
        assert _by(s18_measurements(d, _gate(gates)), "run.epochs_per_day")["verdict"] == ok, factor


# ── the eval rows ────────────────────────────────────────────────────────────────────────────────
def test_pass1_file_reads_the_probe_sampler_and_never_the_ranking_variant(gates, tmp_path):
    rows = s18_measurements(_detail(tmp_path), _gate(gates))
    p1 = _by(rows, "eval.pass1_file")
    # baseline: t0 always (1.0), t3 once in 40 (1/40), four never -> mean over 6 targets
    assert p1["measured"] == pytest.approx((1.0 + 1 / 40) / 6, abs=1e-6)
    assert GATED_VARIANT in p1["source"] and p1["tol"] == "report-only" and p1["verdict"] == "pass"
    c1 = _by(rows, "eval.pass32_file_c1")
    assert c1["measured"] > p1["measured"] and "RANKING KEY" in c1["source"]
    assert "0.101387" in p1["source"], "the pilot's committed number stands beside, never as a target"


def test_the_strata_partition_the_targets_by_the_ambient_names(gates, tmp_path):
    rows = s18_measurements(_detail(tmp_path), _gate(gates))
    comp = _by(rows, "eval.pass32_file_complement_c1")
    reach = _by(rows, "eval.pass32_file_reachable_c1")
    # C1: reachable t0,t1 always solved, t2 never -> 2/3; complement t3,t4 on even draws (n=40,
    # c=20 -> pass@32 = 1), t5 never -> 2/3
    assert reach["measured"] == pytest.approx(2 / 3, abs=1e-6)
    assert comp["measured"] == pytest.approx(2 / 3, abs=1e-6)
    assert "PRIMARY KEY" in comp["source"] and "PRIMARY KEY" not in reach["source"]
    assert "3 of" in comp["source"] and "3 of" in reach["source"]


def test_stratum_pass_at_k_refuses_n_le_k_rather_than_falling_back(tmp_path):
    per = {"a": [True] * 8, "b": [False] * 8}
    assert stratum_pass_at_k(per, None, 8) is None
    r = stratum_pass_at_k(per, None, 4)
    assert r["pass_at_k"] == pytest.approx(0.5) and r["ever_solved"] == 1 and r["n_targets"] == 2
    assert stratum_pass_at_k(per, ["zzz"], 1) is None, "names absent from the shards score nothing"


def test_verdict_counts_dedups_and_reports_disagreement(tmp_path):
    p = _shard(tmp_path, "v.jsonl", [("baseline", "t", 0, True), ("baseline", "t", 0, True),
                                     ("baseline", "t", 1, False), ("baseline", "t", 1, True)])
    counts, conflicts = verdict_counts([p])
    assert counts == {"baseline": {"t": [True, True]}}
    assert conflicts == {"baseline": 1}


def test_the_companions_are_report_only_and_the_calibration_line_carries_both_qualifications(gates, tmp_path):
    rows = s18_measurements(_detail(tmp_path), _gate(gates))
    for r in rows:
        if r["key"] not in ("run.epochs_per_day", "run.peak_vram_gb"):
            assert r["tol"] == "report-only" and r["verdict"] == "pass", r["key"]
    cal = _by(rows, "eval.leanhammer_calibration_report_only")
    assert cal["measured"] == pytest.approx(0.430)
    assert "UPPER BOUND" in cal["source"] and "kernel-level" in cal["source"]
    ho = _by(rows, "run.heldout_loss_union_terminal")
    assert "0.225130" in ho["source"] and "131900" in ho["source"]
    gc = _by(rows, "eval.gold_control_pass1_report_only")
    assert gc["measured"] == 1.0


def test_the_pointer_rows_say_the_run_was_pointer_blind(gates, tmp_path):
    """GAP-RUNS-016's own number, reported beside the eval rows rather than left in the store."""
    rows = s18_measurements(_detail(tmp_path), _gate(gates))
    g = _by(rows, "run.ptr_frac_gold_report_only")
    p = _by(rows, "run.ptr_frac_pred_report_only")
    assert g["measured"] == 0.0 and "GAP-RUNS-016" in g["source"] and g["tol"] == "report-only"
    assert p["measured"] == pytest.approx(1.99e-05) and "BELOW that band" in p["source"]
    d = _detail(tmp_path)
    d["scmd"]["r9"] = {"pred": 0.0047, "gold": 0.0059}
    rows = s18_measurements(d, _gate(gates))
    assert "GAP-RUNS-016" not in _by(rows, "run.ptr_frac_gold_report_only")["source"]
    assert "BELOW" not in _by(rows, "run.ptr_frac_pred_report_only")["source"]


# ══ [S22] reuses this emitter, judged by its own block ═══════════════════════════════════════════
def test_s22_reuses_the_emitter_and_is_judged_by_its_own_thresholds(gates, tmp_path):
    """`[S22].required_measurements` is a subset of what this emitter already produces, so the stage
    gets the same four rows rather than a near-copy that could come to disagree about what
    `eval.pass32_file` means. What must NOT be shared is the bar: an S22 run judged against [S18]'s
    block would be checked against main-150M's epoch rate and a 13.870 GB ceiling.
    """
    t22 = gates["S22"]["thresholds"]
    d = _detail(tmp_path)
    d["scmd"]["rate"]["epochs_per_day"] = t22["epochs_per_day"]
    rows = s18_measurements(d, t22, stage="S22")

    assert set(gates["S22"]["required_measurements"]) <= _keys(rows)
    epd = _by(rows, "run.epochs_per_day")
    assert epd["target"] == pytest.approx(62.82) and epd["verdict"] == "pass"
    assert _by(rows, "run.peak_vram_gb")["target"] == pytest.approx(11.533)


def test_the_two_gated_rows_name_the_derivation_their_own_bar_came_from(gates, tmp_path):
    """A `[m]` row's `source` is a provenance claim. S18's bar is [d] from 161.995 ms over 168,807
    rows; S22's is [d] from 225.533 ms over 195,151. Printing one on the other's row would source a
    number to a run that did not produce it."""
    d = _detail(tmp_path)
    s18 = _by(s18_measurements(d, _gate(gates)), "run.epochs_per_day")["source"]
    s22 = _by(s18_measurements(d, gates["S22"]["thresholds"], stage="S22"),
              "run.epochs_per_day")["source"]
    assert "161.995" in s18 and "168,807" in s18 and "225.533" not in s18
    assert "225.533" in s22 and "195,151" in s22 and "161.995" not in s22
    assert "GAP-RUNS-015" in _by(s18_measurements(d, _gate(gates)), "run.peak_vram_gb")["source"]
    assert "GAP-RUNS-015" not in _by(s18_measurements(d, gates["S22"]["thresholds"], stage="S22"),
                                     "run.peak_vram_gb")["source"]


def test_an_unknown_stage_refuses_rather_than_printing_a_generic_sentence(gates, tmp_path):
    """A silently generic provenance sentence is an unsourced `[m]` claim in a committed report."""
    with pytest.raises(ValueError, match="no epoch pin provenance for stage"):
        s18_measurements(_detail(tmp_path), _gate(gates), stage="S99")
