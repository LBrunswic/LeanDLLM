"""Per-Article counts for a compliance bundle — the figures a constitution status row states.

    python tools/corpus/compliance_summary.py --bundle B --names T [--out summary.json]

Reads a bundle (`tools/corpus/compliance_bundle.py`) and a name table; prints and writes
`scmd.data.compliance.summarise` over its rows, overall and per subset class. Judges nothing — the
compliance suite does that; this is the number the suite's red or green is about.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.data.compliance import RowView, summarise  # noqa: E402
from scmd.lean.ambient import NameUniverse  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--names", required=True)
    ap.add_argument("--out")
    a = ap.parse_args()
    b = json.loads(Path(a.bundle).read_text(encoding="utf-8"))
    u = NameUniverse.load(a.names)
    views: dict[str, list[RowView]] = {"ALL": []}
    for r in b["rows"]:
        v = RowView(row=r["row"], name=r["name"], module=r["module"], source_name=r["source_name"],
                    target=r["target"], proof=r["proof"], n_pointers=r["n_pointers"],
                    opens=tuple(r["opens"]), prefix_source=r["prefix_source"],
                    deps=None if r["deps"] is None else tuple(r["deps"]),
                    deps_boundary_digest=r["deps_boundary_digest"],
                    slots=None if r.get("slots") is None else tuple(r["slots"]))
        views["ALL"].append(v)
        for c in r["classes"]:
            views.setdefault(c, []).append(v)
    out = {"corpus_id": b["corpus_id"], "subset_sha256": b["subset_sha256"],
           "absent": len(b["absent"]), "by_class": {k: summarise(v, u) for k, v in views.items()}}
    for k, s in out["by_class"].items():
        print(f"{k:28s} " + " ".join(f"{kk.split('_', 1)[0]}:{kk.split('_', 1)[1]}={vv}"
                                     for kk, vv in s.items() if kk != "rows") + f" rows={s['rows']}")
    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
