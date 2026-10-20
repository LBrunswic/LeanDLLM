"""The A1 bridge's REFERENCE file from one scored draw job (X-080; WP-H). No Lean, no GPU.

NOT A GATED MEASUREMENT by itself: it writes the reference side `v5e-score --bridge-reference`
reads, in the shape `v5e-score` writes (`per_target.jsonl`: `{target, floor, <column>: [n, c]}`),
plus a `<out>.meta.json` that records the reference job's SAMPLER as
`scmd.eval.v5e_score.sampler_signature` reads it off the job's own manifest — the one thing a
`per_target.jsonl` does not carry, and the thing the bridge refuses to guess.

Why it exists: [S43f]'s committed per-target file (`s43f_v1/score-headline/per_target.jsonl`) was
drawn under the PARALLEL confidence sampler (32 steps), and the v6 deck reads l1seq first. The
like-for-like reference for an l1seq A1 is the post-mortem's l1seq re-draw of `none` seed 1 on the
1,000 (`x064_draws/l1seq160/full1000/seed1/none`, verdicts `full1000/verdicts/seed1.jsonl`;
`doc/v5e-postmortem-2026-10-12.md` §4c), which was scored by `score_l1seq160.py` into aggregates only
— no per-target file existed. The join is `v5e_cli.load_job`'s (decode errors and unverified draws are
failures); the floor flags are copied from a scored campaign's `per_target.jsonl` (or a
`floor.json`'s `reachable`).

Example (node1):
    python tools/measure/bridge_reference.py \\
        --job /data/scmd/data/x064_draws/l1seq160/full1000/seed1/none \\
        --verdicts /data/scmd/data/x064_draws/l1seq160/full1000/verdicts/seed1.jsonl \\
        --floor-from /data/scmd/data/s43f_v1/score-headline/per_target.jsonl \\
        --out /data/scmd/scratch/v6/bridge-ref/none-l1seq-s1-e100.per_target.jsonl
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def floor_targets(path: Path) -> set[str]:
    """The reached targets: a `floor.json`'s `reachable`, or a `per_target.jsonl`'s `floor` flags."""
    txt = path.read_text("utf-8")
    if path.suffix == ".json":
        return set(json.loads(txt)["reachable"])
    return {str(o["target"]) for o in map(json.loads, filter(str.strip, txt.splitlines())) if o.get("floor")}


def build(job_dir: Path, verdict_files: list[Path], floor_from: Path, column: str) -> tuple[list[dict], dict]:
    from scmd.eval.v5e_cli import load_job
    from scmd.eval.v5e_score import sampler_signature
    from scmd.lean.v5e_verify import read_verdicts

    verdicts, n_conf, _ = read_verdicts(verdict_files)
    if n_conf:
        raise SystemExit(f"{n_conf} verdict conflicts across {verdict_files}: verification must be a function")
    job = load_job(job_dir, verdicts)
    floor = floor_targets(floor_from)
    rows = []
    for t in sorted(job.per_target):
        rows.append({"target": t, "floor": t in floor, column: list(job.nc(t))})
    man = job.manifest
    ns = sorted({r[column][0] for r in rows})
    meta = {"_doc": "the bridge reference's provenance (tools/measure/bridge_reference.py); `sampler` is "
                    "v5e_score.sampler_signature of the job's manifest",
            "sampler": sampler_signature(man.get("sampler")), "sampler_entry": man.get("sampler"),
            "column": column, "draws_per_target": ns, "n_targets": len(rows),
            "n_floor": sum(r["floor"] for r in rows), "job": str(job_dir),
            "draws_sha256": man.get("draws_sha256"), "population_sha": man.get("population_sha"),
            "view_id": man.get("view_id"), "checkpoint": man.get("checkpoint"),
            "draw_identity": man.get("draw_identity"),
            "verdicts": {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in verdict_files},
            "floor_from": str(floor_from)}
    return rows, meta


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--job", required=True, help="a draw job directory (manifest.json + draws.jsonl)")
    ap.add_argument("--verdicts", required=True, nargs="+", help="its verdict files")
    ap.add_argument("--floor-from", required=True,
                    help="a scored campaign's per_target.jsonl (its floor flags) or a floor.json")
    ap.add_argument("--column", default="none.seed1.e100")
    ap.add_argument("--out", required=True, help="the reference per_target.jsonl (write-once)")
    a = ap.parse_args(argv)
    out = Path(a.out)
    if out.exists():
        raise SystemExit(f"{out} exists; write-once")
    rows, meta = build(Path(a.job), [Path(p) for p in a.verdicts], Path(a.floor_from), a.column)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), "utf-8")
    Path(str(out) + ".meta.json").write_text(json.dumps(meta, indent=1, sort_keys=True) + "\n", "utf-8")
    print(f"{len(rows)} targets, sampler {meta['sampler']}, draws/target {meta['draws_per_target']}, "
          f"{meta['n_floor']} floor -> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
