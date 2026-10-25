"""`tools/measure/v6_text_guard_calib.py`: the text guard's per-family false refusals on gold proofs,
beside the frozen v5e-era rule — the instrument behind `FORBIDDEN_TOKENS`' calibration line (R22 /
WP-M V11-05 B). Synthetic rows; the real pass reads a release (`--release`)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from tools.measure import v6_text_guard_calib as TG  # noqa: E402

ROWS = [
    {"c": 1, "module": "Mathlib.NumberTheory.Bertrand", "status": "ok", "proof": ":= by\n  run_tac do pure ()"},
    {"c": 2, "module": "Mathlib.Data.Nat.Basic", "status": "ok", "proof": ":= by decide"},
    {"c": 600680, "module": "NavierStokes.PhysicalMeanJetBounds", "status": "ok",
     "proof": ":= by\n  apply nativeMask_comp_jets x₁₀.native.toDomain"},
    {"c": 573993, "module": "NavierStokes.CommonCoverClass", "status": "ok",
     "proof": ":= by\n  exact f (nativeArgument x₂ x₃ 0 + nativeLinear x₀ x₂ x₁₁)"},
    {"c": 5, "module": "Init.Data.Nat.Basic", "status": "ok", "proof": ":= by decide +native"},
    {"c": 6, "module": "P2M.Sol.S_x", "status": "refused", "proof": ":= sorry"},    # not ok: skipped
    {"c": 7, "module": "Std.Data.HashMap", "status": "ok"},                         # no proof: skipped
]


def test_the_calibration_counts_per_family_and_states_what_the_narrowing_moved():
    r = TG.calibrate(ROWS, population={600680: "ns_euler", 5: "init"})
    assert r["n_ok"] == {"init": 1, "mathlib": 2, "ns_euler": 2} and r["n_ok_total"] == 5
    assert r["refused"] == {"init": 1, "mathlib": 1, "ns_euler": 0} and r["refused_total"] == 2
    assert r["refused_by_reason"] == {"init": {"+native": 1}, "mathlib": {"run_tac": 1}}
    # the v5e-era rule refused both NS/Euler rows: the field piece and the arithmetic substring
    assert r["legacy_refused"] == {"init": 1, "mathlib": 1, "ns_euler": 2}
    assert r["legacy_refused_by_reason"]["ns_euler"] == {"+native": 1, "native": 1}
    # a refused gold row that a committed population carries is named; 600680 no longer is
    assert r["refused_in_population"] == [{"c": 5, "module": "Init.Data.Nat.Basic", "population": "init",
                                           "reason": "+native"}]
    assert r["samples"]["mathlib:run_tac"][0]["c"] == 1


def test_the_cli_reads_a_release_s_text_rows_and_writes_its_json(tmp_path):
    rel = tmp_path / "rel"
    (rel / "text").mkdir(parents=True)
    (rel / "text" / "rows.jsonl").write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in ROWS),
                                             "utf-8")
    (rel / "RELEASE.json").write_text(json.dumps({"database_id": "db0"}), "utf-8")
    out = tmp_path / "calib.json"
    assert TG.main(["--release", str(rel), "--out", str(out)]) == 0
    r = json.loads(out.read_text("utf-8"))
    assert r["database_id"] == "db0" and r["refused_total"] == 2 and r["legacy_refused_total"] == 4
    assert "native" not in r["guard"]["forbidden_tokens"] and r["guard"]["native_option"]
