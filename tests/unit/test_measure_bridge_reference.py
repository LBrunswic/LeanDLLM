"""`tools/measure/bridge_reference.py`: one draw job + its verdicts -> the bridge's reference file,
with the job's sampler recorded beside it, read back by `v5e-score`'s loader unchanged."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from tools.measure import bridge_reference as BR  # noqa: E402

L1SEQ = {"class": "ConfidenceSampler", "early_exit": True, "max_take_per_step": 1, "steps": 512,
         "syntax": "l1", "temperature": 0.7}


def _job(tmp_path):
    from scmd.lean.v5e_verify import proof_sha
    d = tmp_path / "job"
    d.mkdir()
    rows, vs = [], []
    for t, solved in (("a", 2), ("b", 0), ("c", 5)):
        for j in range(40):
            txt = f"{t} {j}"
            rows.append({"target": t, "draw": j, "text": txt, "proof_sha": proof_sha(txt), "decode_error": None})
            if j != 39:                       # one draw per target never answered: unverified, a failure
                vs.append({"target": t, "proof_sha": proof_sha(txt),
                           "verdict": "accepted" if j < solved else "rejected"})
    rows.append({"target": "c", "draw": 40, "text": None, "proof_sha": None, "decode_error": "x"})
    (d / "draws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (d / "manifest.json").write_text(json.dumps({"arm": "none", "seed": 1, "sampler": L1SEQ,
                                                 "population_sha": "p" * 64, "draws_sha256": "d" * 64,
                                                 "checkpoint": {"epochs_completed": 100}}))
    v = tmp_path / "v.jsonl"
    v.write_text("".join(json.dumps(x) + "\n" for x in vs))
    fl = tmp_path / "pt.jsonl"
    fl.write_text("".join(json.dumps({"target": t, "floor": t == "b"}) + "\n" for t in "abc"))
    return d, v, fl


def test_the_reference_file_is_the_job_s_counts_and_its_sampler_is_recorded(tmp_path):
    from scmd.eval import v5e_cli as C
    d, v, fl = _job(tmp_path)
    out = tmp_path / "ref" / "r.per_target.jsonl"
    assert BR.main(["--job", str(d), "--verdicts", str(v), "--floor-from", str(fl), "--out", str(out)]) == 0
    rows = {r["target"]: r for r in map(json.loads, out.read_text().splitlines())}
    assert rows["a"]["none.seed1.e100"] == [40, 2] and rows["c"]["none.seed1.e100"] == [41, 5]
    assert rows["b"]["floor"] and not rows["a"]["floor"]
    meta = json.loads(Path(str(out) + ".meta.json").read_text())
    assert meta["sampler"] == "l1seq/steps=512/T=0.7" and meta["draws_per_target"] == [40, 41]
    b = C.load_bridge_reference(out)                       # the meta supplies the sampler
    assert b["reference_sampler"] == "l1seq/steps=512/T=0.7" and b["reference"]["a"] == (40, 2)
    with pytest.raises(SystemExit, match="write-once"):
        BR.main(["--job", str(d), "--verdicts", str(v), "--floor-from", str(fl), "--out", str(out)])
    # a floor.json works as the floor source too
    fj = tmp_path / "floor.json"
    fj.write_text(json.dumps({"reachable": ["a"]}))
    assert BR.floor_targets(fj) == {"a"}
