"""`tools/measure/xhost_v6_read.py` — the 4090-vs-5080 control on v5e-draw jobs (the maintainer's ruling of
2026-11-10, option (a)). On synthetic jobs:
  * tier 1 pairs (target, draw < n) and counts identical ids and texts, and every draw drawn at a smaller batch;
  * tier 2 is `xhost_control`'s statistics: an unchanged candidate reads Δ = 0 everywhere, a candidate that
    solves more reads a positive Δ with a bootstrap CI over targets, Holm across k, McNemar on `solved`;
  * the reader refuses two jobs that are not the same draw (another sampler or checkpoint).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "measure"))
import xhost_v6_read as X  # noqa: E402

from scmd.eval.v5e_score import ACCEPTED  # noqa: E402


def _draws(n_targets, n, *, salt="", batch=32):
    return [{"target": f"T{t}", "draw": d, "proof_sha": f"{t}:{d}{salt}", "ids": [t, d, len(salt)],
             "text": "by simp", "decode_error": None, "batch": batch}
            for t in range(n_targets) for d in range(n)]


def test_tier1_pairs_draws_below_n_and_counts_identity_and_halving():
    ref = X._cut(_draws(3, 10), 4)
    cand = _draws(3, 4)
    cand[0] = {**cand[0], "proof_sha": "other", "ids": [9], "batch": 16}
    t1 = X.tier1(ref, cand, batch_ref=32, batch_cand=32)
    assert (t1["n_pairs"], t1["same_ids"], t1["same_proof_sha"]) == (12, 11, 11)
    assert t1["draws_at_a_smaller_batch"] == {"ref": 0, "cand": 1} and not t1["identical"]
    assert X.tier1(ref, ref, batch_ref=32, batch_cand=32)["identical"]


def test_tier2_reads_zero_on_the_same_job_and_a_signed_delta_on_a_better_one():
    ref = {f"T{t}": [d < (t % 3) for d in range(8)] for t in range(40)}
    same = X.tier2(ref, ref, ks=[1, 4], n_boot=200, boot_seed=0)
    assert all(r["delta"] == 0 and r["p_holm"] == 1.0 for r in same["rows"])
    better = {t: [True] * 8 if i % 2 else v for i, (t, v) in enumerate(ref.items())}
    got = X.tier2(ref, better, ks=[1, 4], n_boot=500, boot_seed=0)
    assert all(r["delta"] > 0 and r["ci95_lo"] > 0 for r in got["rows"])
    assert got["solved_cand_only"] > 0 and got["solved_ref_only"] == 0 and got["mcnemar_solved_p"] < 0.05


def test_accepted_reads_the_verdicts_through_the_scorer_join():
    draws = _draws(2, 3)
    verdicts = {("T0", "0:1"): ACCEPTED, ("T1", "1:0"): "rejected"}
    assert X.accepted(draws, verdicts) == {"T0": [False, True, False], "T1": [False, False, False]}


def _job(root: Path, name: str, *, n: int, sampler: dict) -> Path:
    d = root / name
    d.mkdir()
    (d / "draws.jsonl").write_text("".join(json.dumps(x) + "\n" for x in _draws(2, n)), encoding="utf-8")
    (d / "manifest.json").write_text(json.dumps({
        "arm": "a1", "seed": 1, "view_id": "v", "population_sha": "p", "checkpoint": {"step": 1},
        "draw": {"n": n, "batch": 32, "temperature": 0.7}, "sampler": sampler}), encoding="utf-8")
    return d


def test_the_reader_refuses_two_jobs_that_are_not_the_same_draw(tmp_path):
    a = _job(tmp_path, "a", n=8, sampler={"class": "ConfidenceSampler", "steps": 512})
    b = _job(tmp_path, "b", n=4, sampler={"class": "ConfidenceSampler", "steps": 32})
    v = tmp_path / "v.jsonl"
    v.write_text("", encoding="utf-8")
    with pytest.raises(SystemExit, match="not the same draw"):
        X.main(["--ref-draws", str(a), "--ref-verdicts", str(v), "--cand-draws", str(b),
                "--cand-verdicts", str(v), "--n", "4"])
    with pytest.raises(SystemExit, match="< --n 8"):
        X.main(["--ref-draws", str(a), "--ref-verdicts", str(v), "--cand-draws", str(b),
                "--cand-verdicts", str(v), "--n", "8"])
