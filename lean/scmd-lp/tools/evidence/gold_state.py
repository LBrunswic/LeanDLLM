"""#31 GoldLink: the tree gold control's model state and its input, re-read from the run's own files.

The one full sidecar-source control on disk is `/data/scmd/scratch/tree-train/lean/gold-control-full` (2026-10-13,
v5e sidecar, test1000; `run.end` stamps it, `stdout.log` says `EXIT=0`). The model state
(`Scmd.Tree.GoldControl.GoldState`) is per target what the path made of its gold tree (`Outcome`) and the
verifier's verdict on each printed one; both are the control's own per-target record `rows.jsonl`
(`tree_gold_control.py:282-322`: `class` is the verifier's verdict for a printed row), cross-checked here against
the verifier's `verdicts.jsonl` by `(target, proof_sha)`. A printed text is identified by its `proof_sha`
(`v5e_verify.proof_sha` of the printed text), which stands for the text in the Lean state.

The input (`GoldCmd`): the run's argv (`stderr.log`, the `/usr/bin/time -v` record) ran the 2026-10-13 script, whose
`--scmd-bench`/`--spec` defaulted; the effective values are the checkouts and specs `control.json` records under
`pins`, and the `OraclePins` fields are re-read from them as `v5e_verify.check_pins` reads them
(v5e_verify.py:596-649): RELEASE.json/MANIFEST.json `database_id`, the workspace's `lean-toolchain`, the release's
`source.toolchain`, the spec's `expect_toolchain`, and (package, workspace rev, release-built rev, spec rev) for the
spec's `package` and every `expect_revs` entry. Read-only.

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        lean/scmd-lp/tools/evidence/gold_state.py --out /data/scmd/scratch/v6/lp-evidence/gold_state.json
"""
from __future__ import annotations

import argparse
import json
import tomllib
from pathlib import Path


def pins_of(spec: str, release: str) -> dict:
    sp = tomllib.loads(Path(spec).read_text(encoding="utf-8"))
    ws = Path(sp["source"]["workspace"])
    rel = Path(release)
    man = json.loads((rel / "MANIFEST.json").read_text(encoding="utf-8"))
    rj = json.loads((rel / "RELEASE.json").read_text(encoding="utf-8"))
    src = man.get("source") or {}
    lake = json.loads((ws / "lake-manifest.json").read_text(encoding="utf-8"))
    revs = {p["name"]: p.get("rev") for p in lake.get("packages", [])}
    pkg = str(sp["source"]["package"])
    packages = [[pkg, revs.get(pkg), src.get("package_rev"), sp["source"].get("expect_rev")]]
    built = {str(k): v for k, v in (src.get("packages") or {}).items() if v is not None}
    for name, want in sorted((sp["source"].get("expect_revs") or {}).items()):
        have = revs.get(name) if name in revs else (src.get("githash") if name == "lean4" else None)
        packages.append([name, have, built.get(name), str(want)])
    return {"releaseDatabaseId": str(rj.get("database_id") or man.get("database_id")),
            "manifestDatabaseId": man.get("database_id"),
            "workspaceToolchain": (ws / "lean-toolchain").read_text(encoding="utf-8").strip(),
            "releaseToolchain": src.get("toolchain"), "specToolchain": sp["source"].get("expect_toolchain"),
            "packages": packages}


def outcome(r: dict) -> dict:
    if "tree_print" not in r:
        return {"kind": "renderError" if str(r.get("class", "")).startswith("render_error") else "noGoldTree"}
    if str(r.get("class", "")).startswith("tree_print_failed"):
        return {"kind": "printFailed"}
    return {"kind": "printed", "proof_sha": r["proof_sha"], "verdict": r["class"]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="/data/scmd/scratch/tree-train/lean/gold-control-full")
    ap.add_argument("--out", default="", help="write the document here too (stdout always)")
    a = ap.parse_args()
    run = Path(a.run)
    ctl = json.loads((run / "control.json").read_text(encoding="utf-8"))
    rows = [json.loads(ln) for ln in (run / "rows.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    vlines = [json.loads(ln) for ln in (run / "verdicts.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    vmap = {(v["target"], v["proof_sha"]): v["verdict"] for v in vlines}
    items, disagree = [], 0
    for r in rows:
        o = outcome(r)
        if o["kind"] == "printed" and vmap.get((r["target"], o["proof_sha"])) != o["verdict"]:
            disagree += 1
        items.append({"key": r["target"], "c": int(r["c"]), "module": r["module"], **o})
    tp, vf = ctl["pins"]["tree_print"], ctl["pins"]["verify"]
    lines = (run / "stderr.log").read_text(encoding="utf-8").splitlines()
    cmd = next(ln for ln in lines if "Command being timed:" in ln).split(":", 1)[1].strip().strip('"')
    exit_status = int(next(ln for ln in lines if "Exit status:" in ln).split(":")[1])
    out = {"format": "scmd-lp-evidence/gold-state/1", "run": str(run), "argv_recorded": cmd, "exit": exit_status,
           "cmd": {"source": ctl["source"], "sidecar": ctl["sidecar"], "config": ctl["config"],
                   "population": ctl["population"], "populationKey": ctl["population_key"],
                   "loadSeed": ctl["load"][0], "loadEpoch": ctl["load"][1], "release": tp["release"],
                   "scmdBench": tp["scmd_bench"], "spec": tp["spec"], "jobs": ctl["lean_caps"]["jobs"],
                   "out": str(run), "verifyScmdBench": vf["scmd_bench"], "verifyCommit": vf["scmd_bench_commit"],
                   "pins": pins_of(tp["spec"], tp["release"]), "verifyPins": pins_of(vf["spec"], vf["release"])},
           "items": items, "n_items": len(items), "verdicts_jsonl_lines": len(vlines),
           "rows_vs_verdicts_disagree": disagree, "view_id": ctl.get("view_id")}
    if a.out:
        Path(a.out).write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "items"}, sort_keys=True))


if __name__ == "__main__":
    main()
