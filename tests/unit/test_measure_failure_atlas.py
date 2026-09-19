"""`failure_atlas` on a synthetic pair of arms — the reducer's three refusals and its one choice.

It classifies nothing itself (`failure_taxonomy.classify`) and estimates nothing itself
(`s18.stratum_pass_at_k`), so what is worth testing is the JOIN: that a verified draw is not
counted as a failure mode, that the per-target bucket is the mode over failing draws with the
histogram kept, that arms with different draw counts are REFUSED rather than compared, and that the
cross-arm cell names the loser's failure and not merely its absence.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / "tools" / "measure" / "failure_atlas.py"

NAMES = ["T0", "T1", "T2"]
REACH = ["T0"]


def _write(d: Path, rows, verds):
    d.mkdir(parents=True, exist_ok=True)
    (d / "screen-scmd-C1_quota_over_eligible.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    (d / "verdicts.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in verds), encoding="utf-8")


def _draw(decl, draw, source, gold="exact foo"):
    return {"variant": "C1_quota_over_eligible", "decl": decl, "draw": draw, "source": source,
            "gold_proof": gold, "errors": [], "base_names": ["a", "b"], "n_ptr": 0}


def _verd(decl, draw, ok):
    return {"variant": "C1_quota_over_eligible", "decl": decl, "draw": draw, "verified": ok}


def _fixture(tmp_path, *, x_solves=("T1",), y_solves=(), n_draws=2, y_n_draws=None):
    y_n = y_n_draws or n_draws
    for label, solves, n in (("x", x_solves, n_draws), ("y", y_solves, y_n)):
        rows, verds = [], []
        for decl in NAMES:
            for i in range(n):
                ok = decl in solves and i == 0
                # an UNBALANCED source classifies P3; a plain one lands P8
                rows.append(_draw(decl, i, "exact (foo" if decl == "T2" else "exact foo"))
                verds.append(_verd(decl, i, ok))
        _write(tmp_path / label, rows, verds)
    pops = tmp_path / "pops.json"
    pops.write_text(json.dumps({"populations": {"heldout600": {
        "names": NAMES, "population_sha": "deadbeef"}}}), encoding="utf-8")
    amb = tmp_path / "amb.json"
    amb.write_text(json.dumps({"reachable_decls": REACH}), encoding="utf-8")
    return pops, amb


def _run(tmp_path, pops, amb, *extra):
    out = tmp_path / "atlas"
    r = subprocess.run(
        [sys.executable, str(TOOL), "--arm", f"x={tmp_path / 'x'}", "--arm", f"y={tmp_path / 'y'}",
         "--populations", str(pops), "--ambient", str(amb), "--k", "1", "--out", str(out), *extra],
        capture_output=True, text=True, cwd=REPO)
    return r, out


def test_the_cross_arm_cell_names_the_losers_failure_and_not_merely_its_absence(tmp_path):
    pops, amb = _fixture(tmp_path, x_solves=("T1",))
    r, out = _run(tmp_path, pops, amb)
    assert r.returncode == 0, r.stderr
    d = json.loads((out / "atlas.json").read_text(encoding="utf-8"))
    cell = d["cross"]["x_not_y"]
    assert cell["n"] == 1 and cell["decls"] == ["T1"]
    assert cell["loser_modal_buckets"], "a cross-arm cell with no bucket is a list of names"
    ex = cell["examples"][0]
    assert ex["decl"] == "T1" and ex["loser"] == "y" and ex["winner"] == "x"
    assert ex["emitted"] and ex["gold"], "the example must carry what was emitted AND the gold"
    assert d["cross"]["y_not_x"]["n"] == 0


def test_a_verified_draw_is_not_counted_as_a_failure_mode(tmp_path):
    pops, amb = _fixture(tmp_path, x_solves=("T1",))
    _, out = _run(tmp_path, pops, amb)
    d = json.loads((out / "atlas.json").read_text(encoding="utf-8"))
    comp = d["arms"]["x"]["by_stratum"]["complement"]
    # T1 and T2 are the complement; T1 has 2 draws of which 1 verified, T2 has 2 and none did
    assert sum(comp["failing_draws_by_bucket"].values()) == 3


def test_arms_with_different_draw_counts_are_REFUSED_rather_than_compared(tmp_path):
    pops, amb = _fixture(tmp_path, n_draws=2, y_n_draws=3)
    r, _ = _run(tmp_path, pops, amb)
    assert r.returncode != 0
    assert "different draw counts" in (r.stdout + r.stderr)


def test_the_refusal_can_be_overridden_only_explicitly(tmp_path):
    pops, amb = _fixture(tmp_path, n_draws=2, y_n_draws=3)
    r, out = _run(tmp_path, pops, amb, "--allow-unequal-draws")
    assert r.returncode == 0, r.stderr
    assert (out / "atlas.json").is_file()


def test_a_missing_verdicts_file_refuses_rather_than_reporting_draws_alone(tmp_path):
    pops, amb = _fixture(tmp_path)
    (tmp_path / "y" / "verdicts.jsonl").unlink()
    r, _ = _run(tmp_path, pops, amb)
    assert r.returncode != 0
    assert "no verdicts" in (r.stdout + r.stderr)


def test_the_artifact_declares_itself_not_a_measurement(tmp_path):
    pops, amb = _fixture(tmp_path)
    _, out = _run(tmp_path, pops, amb)
    d = json.loads((out / "atlas.json").read_text(encoding="utf-8"))
    assert "no required_measurement" in d["not_a_measurement"]
    assert d["population_sha"] == "deadbeef"


def test_the_modal_bucket_keeps_the_histogram_beside_it(tmp_path):
    """A target that fails three different ways is the one worth looking at, and a mode alone
    hides it."""
    pytest.importorskip("json")
    pops, amb = _fixture(tmp_path)
    _, out = _run(tmp_path, pops, amb)
    d = json.loads((out / "atlas.json").read_text(encoding="utf-8"))
    per = d["arms"]["x"]["by_stratum"]["complement"]
    assert per["targets_by_modal_bucket"], "no modal bucket recorded for any target"
    assert set(per["failing_draws_by_bucket"]) >= {"P3", "P8"}
