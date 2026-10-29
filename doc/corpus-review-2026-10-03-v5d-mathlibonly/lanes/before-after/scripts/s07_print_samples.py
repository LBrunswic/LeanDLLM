"""s07 — print the seeded reservoirs (s03: out/v5c_ptr_samples.json; s04: out/v5d_ref_samples.json) for hand
checking: up to N items per class, in reservoir order (the reservoir is seeded, 20261003).
Usage: s07_print_samples.py <v5c|v5d> [N] [class-substring]"""
import json
import sys
from pathlib import Path
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out")
side = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 20
want = sys.argv[3] if len(sys.argv) > 3 else ""
d = json.load(open(OUT / ("v5c_ptr_samples.json" if side == "v5c" else "v5d_ref_samples.json")))
seen = d.get("classes_seen") or d.get("seen")
for cls in sorted(d["samples"]):
    if want not in cls:
        continue
    items = d["samples"][cls]
    print(f"===== {cls}  (seen {seen.get(cls)}; showing {min(N, len(items))})")
    for i, it in enumerate(items[:N]):
        print(f"[{i}]", json.dumps(it, ensure_ascii=False))
