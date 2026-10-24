"""#30 SidecarLink: what the v5e sidecar build READ, re-read from its inputs on disk (the model state
`Scmd.Tree.Sidecar.BuildState`), and the build's argv and exit status from its `/usr/bin/time` record.

No v6 sidecar exists (the v6 tree dump, `/data/scmd/scratch/v6/tree/full`, is still running), so the link is
replayed on the ONE built sidecar, the v5e one (`/data/scmd/scratch/tree-train/sidecar`, built 2026-10-12 as
`--out …/sidecar.new` and renamed). The state is what `scmd.data.tree.build.main` reads before it writes
(build.py:772-790, 935-951): the view's `view_id`, the sha256 of its `manifest.json` and `splits.json`, the
manifest's `files` entries for `examples/const.i64` and `examples/proof_holes.i32`, its tokenizer id, its example
count, and the population fixture's `test1000` `view_id`/`names_sha256`. Read-only.

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        lean/scmd-lp/tools/evidence/sidecar_state.py --out /data/scmd/scratch/v6/lp-evidence/sidecar_state.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def time_record(p: Path) -> dict:
    lines = [ln.strip() for ln in p.read_text(encoding="utf-8").splitlines()]
    cmd = next(ln for ln in lines if ln.startswith("Command being timed:"))
    exit_line = next(ln for ln in lines if ln.startswith("Exit status:"))
    return {"command": cmd.split(":", 1)[1].strip().strip('"'), "exit": int(exit_line.split(":")[1])}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", default="/data/scmd/shards/corpus_v5e_ml_view")
    ap.add_argument("--populations", default="/home/maxbrain/LeanDLLM-lp2/tests/fixtures/eval_populations_v5e.json")
    ap.add_argument("--build-log", default="/data/scmd/scratch/tree-train/sidecar.build.log")
    ap.add_argument("--sidecar", default="/data/scmd/scratch/tree-train/sidecar")
    ap.add_argument("--out", default="", help="write the document here too (stdout always)")
    a = ap.parse_args()
    view = Path(a.view)
    man = json.loads((view / "manifest.json").read_text(encoding="utf-8"))
    t1000 = json.loads(Path(a.populations).read_text(encoding="utf-8"))["populations"]["test1000"]
    state = {"viewId": man["view"]["view_id"], "viewManifestSha": sha256_file(view / "manifest.json"),
             "viewConstSha": man["files"]["examples/const.i64"],
             "viewProofHolesSha": man["files"]["examples/proof_holes.i32"],
             "tokenizerId": man["tokenizer"]["tokenizer_id"], "nExamples": int(man["n_examples"]),
             "splitsSha": sha256_file(view / "splits.json"), "popViewId": t1000["view_id"],
             "popSha": t1000["names_sha256"]}
    tr = time_record(Path(a.build_log))
    out = {"format": "scmd-lp-evidence/sidecar-state/1", "view": str(view), "populations": a.populations,
           "populations_sha256": sha256_file(Path(a.populations)), "state": state, "build": tr,
           "sidecar": a.sidecar, "sidecar_manifest_sha256": sha256_file(Path(a.sidecar) / "manifest.json")}
    if a.out:
        Path(a.out).write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    main()
