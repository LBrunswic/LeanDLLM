"""Canonicalise a resumed extraction's append-log into the file a freeze may read (WR-128).

`extract-corpus` appends: a module re-extracted after a timeout, an options fix or a binary swap
gets a SECOND line, and `modules_already_done` reads the last one — but a shard build reads every
line. corpus_v5's P2M log had 32,039 lines for 23,944 modules. This writes, for each of
`records.jsonl` and `deps.jsonl`, the LAST line per module, keeps only modules present in BOTH
files (a record without a fused deps row is a module the resume will redo, not a corpus row),
verifies the two files agree on `source_sha256` per module, and reports what it dropped. It
never edits the log it reads. `--require-provenance` refuses any surviving line without the
`provenance` object `record_provenance` writes, which is the freeze's setting.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def last_lines(path: Path) -> tuple[dict[str, str], Counter]:
    last: dict[str, str] = {}
    c: Counter = Counter()
    with path.open(encoding="utf-8") as f:
        for line in f:
            c["lines"] += 1
            try:
                r = json.loads(line)
            except ValueError:
                c["unparseable"] += 1
                continue
            if r["module"] in last:
                c["superseded"] += 1
            last[r["module"]] = line if line.endswith("\n") else line + "\n"
    c["modules"] = len(last)
    return last, c


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in-dir", required=True, help="holds records.jsonl and deps.jsonl (the append logs)")
    ap.add_argument("--out-dir", required=True, help="written: records.jsonl, deps.jsonl, CANON.json")
    ap.add_argument("--require-provenance", action="store_true")
    ap.add_argument("--library", default="", help="keep only rows of this `library` (e.g. flt_p2m)")
    args = ap.parse_args()
    src, dst = Path(args.in_dir), Path(args.out_dir)
    dst.mkdir(parents=True, exist_ok=True)
    rec, rc = last_lines(src / "records.jsonl")
    dep, dc = last_lines(src / "deps.jsonl")
    both = sorted(set(rec) & set(dep))
    report = {"records": dict(rc), "deps": dict(dc), "in_both": len(both),
              "record_only": sorted(set(rec) - set(dep)), "deps_only": sorted(set(dep) - set(rec)),
              "sha_mismatch": [], "not_ok": [], "no_provenance": [], "other_library": 0}
    kept = 0
    with (dst / "records.jsonl").open("w", encoding="utf-8") as fr, \
         (dst / "deps.jsonl").open("w", encoding="utf-8") as fd:
        for m in both:
            r, d = json.loads(rec[m]), json.loads(dep[m])
            if args.library and (r.get("library") != args.library or d.get("library") != args.library):
                report["other_library"] += 1
                continue
            if r.get("source_sha256") != d.get("source_sha256"):
                report["sha_mismatch"].append(m)
                continue
            if not (r.get("ok") and d.get("ok")):
                report["not_ok"].append(m)
                continue
            if args.require_provenance and not (r.get("provenance") and d.get("provenance")):
                report["no_provenance"].append(m)
                continue
            fr.write(rec[m])
            fd.write(dep[m])
            kept += 1
    report["kept"] = kept
    (dst / "CANON.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    print(f"records {rc['lines']} lines / {rc['modules']} modules ({rc['superseded']} superseded) · "
          f"deps {dc['lines']} / {dc['modules']} ({dc['superseded']} superseded) · in both {len(both)} · "
          f"kept {kept} · record-only {len(report['record_only'])} · sha mismatch {len(report['sha_mismatch'])} "
          f"· not ok {len(report['not_ok'])} · no provenance {len(report['no_provenance'])}")
    return 1 if (report["sha_mismatch"] or report["no_provenance"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
