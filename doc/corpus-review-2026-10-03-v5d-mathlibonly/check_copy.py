"""The node1 copy of the release equals the release: every file MANIFEST.json lists has its sha256
(streamed, low memory), and nothing else is present. Prints a JSON summary."""
import hashlib
import json
import sys
from pathlib import Path

REL = Path(sys.argv[1])
m = json.loads((REL / "MANIFEST.json").read_text())
bad, missing = [], []
for rel, want in sorted(m["files"].items()):
    p = REL / rel
    if not p.is_file():
        missing.append(rel)
        continue
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 22), b""):
            h.update(b)
    if h.hexdigest() != want:
        bad.append(rel)
listed = set(m["files"]) | {"MANIFEST.json"}
extra = sorted(str(p.relative_to(REL)) for p in REL.rglob("*") if p.is_file()
               and str(p.relative_to(REL)) not in listed)
print(json.dumps({"database_id": m["database_id"], "n_listed": len(m["files"]), "n_bad": len(bad),
                  "n_missing": len(missing), "bad": bad[:20], "missing": missing[:20],
                  "extra_files": extra[:40], "n_extra": len(extra)}, indent=1))
