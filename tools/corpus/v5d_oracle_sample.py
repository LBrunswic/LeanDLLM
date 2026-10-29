"""The gold oracle's pinned targets for `[S43d]`: 1,000 module-qualified pairs drawn from corpus_v5c's
rows, stratified by the atlas ROLE, seed 20260929.

    PYTHONPATH=$PWD PYTHONNOUSERSITE=1 python tools/corpus/v5d_oracle_sample.py tests/fixtures/v5d_oracle_sample.json

`[S43d]`'s `gold_render_oracle_frac` is measured on these: Lean elaborates each pair's decoded gold
against its decoded target. The plan (D-0) draws them NOW, before any v5d database exists, so the
population cannot be chosen after its rows are seen. A pair absent from v5d is reported by the
measurement and never replaced.

The draw mirrors the v5c review's (`doc/corpus-review-2026-09-28/build_dossiers.py`). It uses the
atlas role, a fixed allocation in the review's proportions scaled from 200 to 1,000, and rows joined
to their `records.jsonl` declarations by the shard's declaration ordinal (`ShardReader.decl_ords`,
the build's own join). A pair is (module, full name): a bare name is not an identity across the
FLT closure, where 2,826 user names are shared by 10,470 constants (scmd-bench's flt-base).

NOT A GATED MEASUREMENT: it fixes a population and measures nothing.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scmd.data.shard import ShardReader  # noqa: E402

SHARD = Path("/data/scmd/shards/corpus_v5c")
RECORDS = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
SEED = 20260929
#: the review's allocation (60/60/30/25/25 of 200), times five
ALLOC = {5: 300, 2: 300, 1: 150, 3: 125, 4: 125}
ROLE_NAMES = {1: "solution (FLT/P2M flagship)", 2: "solution_helper (local lemma in a P2M solution file)",
              3: "theorem_shim (FLT Theorems.*)", 4: "definition_support (FLT Definitions.*)",
              5: "library (mathlib)"}


def main() -> int:
    out = Path(sys.argv[1])
    z = np.load(SHARD / "atlas.npz")
    rng = np.random.default_rng(SEED)
    rows: list[tuple[int, int]] = []
    for role, n in ALLOC.items():
        idx = np.flatnonzero(z["role"] == role)
        rows += [(role, int(i)) for i in sorted(rng.choice(idx, size=n, replace=False))]
    reader = ShardReader(SHARD, check_geometry=False)
    ords = reader.decl_ords()
    want = {int(ords[i]): (role, i) for role, i in rows}
    if len(want) != len(rows):
        raise SystemExit(f"{len(rows) - len(want)} sampled rows share a declaration ordinal")
    got: dict[int, dict] = {}
    ordinal = 0
    sha = hashlib.sha256()
    with RECORDS.open("rb") as fh:
        for raw in fh:
            sha.update(raw)
            for d in (json.loads(raw).get("decls") or ()):
                if ordinal in want:
                    role, i = want[ordinal]
                    got[i] = {"row": i, "role": role, "module": d["module"], "full_name": d["full_name"],
                              "keyword": d.get("keyword"), "is_private": bool(d.get("is_private"))}
                ordinal += 1
    built_from = json.loads((SHARD / "manifest.json").read_text())["extra"]["records_sha"]
    if sha.hexdigest() != built_from:
        raise SystemExit(f"records.jsonl is not the file v5c was built from ({sha.hexdigest()[:16]} != "
                         f"{built_from[:16]}): the ordinal join would be wrong")
    missing = sorted(i for _, i in rows if i not in got)
    if missing:
        raise SystemExit(f"{len(missing)} sampled rows have no record, e.g. {missing[:5]}")
    pairs = sorted(got.values(), key=lambda p: (p["role"], p["row"]))
    doc = {
        "_what": "The [S43d] gold oracle's pinned population: module-qualified (module, full_name) pairs "
                 "drawn from corpus_v5c rows before any v5d database existed. A pair absent from v5d is "
                 "reported, never replaced. Built by tools/corpus/v5d_oracle_sample.py.",
        "seed": SEED, "alloc": {str(k): v for k, v in ALLOC.items()},
        "role_names": {str(k): v for k, v in ROLE_NAMES.items()},
        "source_corpus_id": reader.manifest.corpus_id, "records_sha256": sha.hexdigest(),
        "n_pairs": len(pairs), "pairs": pairs,
    }
    out.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"n_pairs": len(pairs), "by_role": {str(r): sum(p["role"] == r for p in pairs) for r in ALLOC},
                      "n_private": sum(p["is_private"] for p in pairs)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
