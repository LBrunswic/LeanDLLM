"""Every `fvar` occurrence (a use or binder of a LOCAL, per the elaborator's info trees) inside a stored
`ok` proof whose text is not a canonical local name. Article 4 says every local of a proof is renamed;
`verify`'s locals_are_canonical only checks the `renamed` pairs and render locals, not the proof text.
Excludes `this` (documented: never renamed) and `_`/empty text. Reads dossiers only."""
import json, re
from pathlib import Path
ROOT = Path("/data/scmd/scratch/v5d/ml-review")
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
rows = json.load(open(ROOT / "sample.json"))["hand-b"]
out, n_rows, n_fvar = {}, 0, 0
for r in rows:
    j = json.load(open(ROOT / "dossiers" / f"{r}.json"))
    if j["status"] != "ok":
        continue
    n_rows += 1
    bad = []
    for o in j.get("proof_records") or []:
        if o["t"] == "occ" and o.get("prov") == "fvar":
            n_fvar += 1
            t = o["text"]
            if t in ("this", "_", "") or CANON.match(t) or not o.get("original"):
                continue
            bad.append((o["s"], o["e"], t, o.get("kind"), o.get("binder")))
    if bad:
        out[r] = {"name": j["name"], "noncanonical": bad}
        print(r, j["name"], bad)
print({"n_ok_rows": n_rows, "n_fvar_occ": n_fvar, "rows_with_noncanonical": len(out)})
json.dump(out, open(ROOT / "lanes/hand-b/noncanonical_fvar_uses.json", "w"), ensure_ascii=False, indent=1)
