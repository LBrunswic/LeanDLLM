"""MEASURED: locals in stored proofs that are NOT canonical (xᵢ/hᵢ), per hand-a ok row.
A local is: an `occ` with prov fvar (a recorded use of a local) or a `local` binder record, both
mapped into the proof by proof_records_of. Allowed non-canonical texts: `this`, `_`, empty (anonymous
binder), hygienic. Reads only dossiers/<row>.json."""
import json, re, collections
from pathlib import Path
ROOT = Path("/data/scmd/scratch/v5d/ml-review")
CANON = re.compile(r"[xh][₀-₉]+")
rows = json.loads((ROOT / "sample.json").read_text())["hand-a"]
res = {}
for r in rows:
    d = json.loads((ROOT / "dossiers" / f"{r}.json").read_text())
    if d["status"] != "ok":
        continue
    p = d["proof"]
    bad = collections.Counter()
    for o in d["proof_records"] or []:
        if (o["t"] == "occ" and o.get("prov") == "fvar") or o["t"] == "local":
            t = p[o["s"]:o["e"]]
            t0 = t.split(".")[0]
            if t0 in ("", "this", "_") or CANON.fullmatch(t0):
                continue
            bad[(o["t"], t)] += 1
    if bad:
        res[r] = {f"{k[0]}:{k[1]}": v for k, v in bad.items()}
for r, v in res.items():
    print(r, v)
print("rows with a non-canonical local text:", len(res))
(Path(__file__).parent / "localcheck.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
