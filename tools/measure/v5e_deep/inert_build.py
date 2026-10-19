"""Arm 3's INERT PROOF, build half (plan cozy-humming-stardust §B "Inert proof"; REPORT-ONLY).

`cli2 build --spec <the encode spec> --limit N` run once with the OLD view code and once with the NEW
must write the same view: every file the manifest lists (examples/, universe/, consts.jsonl,
modules.txt) byte-identical by sha256, re-hashed from disk, and the manifests equal but for what
names the code or the run rather than the data — `view.code_sha` and `view.view_id` (they fold the
code, which is the point), `stats.seconds` (wall time) and `tokenizer.artifact` (the checkout the
tokenizer was loaded from; its `tokenizer_id` must be equal).

    python tools/measure/v5e_deep/inert_build.py <old view dir> <new view dir> [--out <json>]
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path

#: manifest paths that name the code or the run, not the data
VOLATILE = (("view", "code_sha"), ("view", "view_id"), ("stats", "seconds"), ("tokenizer", "artifact"))


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def compare(a: Path, b: Path) -> dict:
    ma, mb = (json.loads((d / "manifest.json").read_text(encoding="utf-8")) for d in (a, b))
    files = sorted(set(ma["files"]) | set(mb["files"]))
    disk = {f: (_sha(a / f) if (a / f).is_file() else None, _sha(b / f) if (b / f).is_file() else None)
            for f in files}
    differ = [f for f, (x, y) in disk.items() if x != y or x is None]
    stale = [f for f in files if ma["files"].get(f) != disk[f][0] or mb["files"].get(f) != disk[f][1]]
    xa, xb = copy.deepcopy(ma), copy.deepcopy(mb)
    vol = {}
    for path in VOLATILE:
        va, vb = xa, xb
        for k in path[:-1]:
            va, vb = va.get(k, {}), vb.get(k, {})
        vol["/".join(path)] = [va.pop(path[-1], None), vb.pop(path[-1], None)]
    xa.pop("files"), xb.pop("files")
    man_diff = sorted(k for k in set(xa) | set(xb) if xa.get(k) != xb.get(k))
    return {"a": str(a), "b": str(b), "n_files": len(files), "files_differ": differ,
            "manifest_file_shas_stale": stale, "manifest_keys_differ_beyond_volatile": man_diff,
            "volatile": vol, "n_examples": [ma["n_examples"], mb["n_examples"]],
            "n_universe": [ma["n_universe"], mb["n_universe"]],
            "identical": not differ and not stale and not man_diff
            and ma["tokenizer"]["tokenizer_id"] == mb["tokenizer"]["tokenizer_id"],
            "file_shas": {f: disk[f][0] for f in files}}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    res = compare(Path(args.a), Path(args.b))
    if args.out:
        Path(args.out).write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "file_shas"}, indent=1))
    return 0 if res["identical"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
