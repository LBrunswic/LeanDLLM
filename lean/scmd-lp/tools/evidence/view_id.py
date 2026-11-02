"""#3 ViewIdDerivesClaim: re-derive the encode view's `view_id` with the code's own function.

`scmd.data.view.spec2.view_id2(spec, tokenizer_id, code)` is `sha256(canonical{format, database_id,
tokenizer_id, spec.raw, code_sha})` (spec2.py:351-355); it reads `spec.database_id` and `spec.raw` only, so it is
called on the manifest's own `view.spec` table and `view.database_id`, with the manifest's `tokenizer.tokenizer_id`
and `view.code_sha` — exactly what `ViewIdDerivesClaim` instantiates. The hash stays the External's. Read-only.

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        lean/scmd-lp/tools/evidence/view_id.py --out /data/scmd/scratch/v6/lp-evidence/view_id.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--view", default="/data/scmd/shards/corpus_v6_ml_view")
    ap.add_argument("--out", default="", help="write the document here too (stdout always)")
    a = ap.parse_args()
    from scmd.data.view.spec2 import FORMAT, _canon, view_id2

    man_path = Path(a.view) / "manifest.json"
    man = json.loads(man_path.read_text(encoding="utf-8"))
    v = man["view"]
    spec = SimpleNamespace(database_id=v["database_id"], raw=v["spec"])
    tok = man["tokenizer"]["tokenizer_id"]
    out = {"format": "scmd-lp-evidence/view-id/1", "view": a.view,
           "manifest_sha256": hashlib.sha256(man_path.read_bytes()).hexdigest(),
           "view_format": FORMAT, "database_id": v["database_id"], "tokenizer_id": tok,
           "code_sha": v["code_sha"], "spec_canon_sha256": hashlib.sha256(_canon(v["spec"])).hexdigest(),
           "recorded": v["view_id"], "derived": view_id2(spec, tok, code=v["code_sha"])}
    if a.out:
        Path(a.out).write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    main()
