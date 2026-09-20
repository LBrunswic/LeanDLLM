"""`[S42]`'s new dedup axis: corpus_v5 contains mathlib TWICE, at two revisions (caveats §8).

v5 extracts mathlib at `db584cd6` (v4.33.1); v2/v3 extracted it at `fabf563a` (v4.31.0). Most
declarations are identical, some renamed, some gone, some new — and a Jaccard threshold tuned on
mathlib-against-batteries says nothing about mathlib-against-mathlib. So the row is REPORT-ONLY on
first sight and this tool measures the distribution the bound will be written against:

  identical   same full_name, same statement text (normalised whitespace)
  restated    same full_name, different statement
  renamed     different full_name, same statement text found elsewhere in the old revision
  new         neither the name nor the statement exists at the old revision
  gone        old-revision names absent at the new one (reported from the other side)

`extract.cross_revision_dup_frac` = identical / (v5 mathlib declarations). Reads two
`records.jsonl` files (last line per module), keeps `library == mathlib` or unlabelled rows (the
v2/v3 mathlib rows carry no `library`), and writes the measurement rows plus the distribution.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter
from pathlib import Path
from typing import Any

WS = re.compile(r"\s+")


def norm(s: str | None) -> str:
    return WS.sub(" ", (s or "").strip())


def load(path: Path, library: str) -> dict[str, str]:
    """`full_name -> normalised statement` over the last record per module."""
    last: dict[str, dict[str, Any]] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            lib = r.get("library") or "mathlib"
            if lib != library:
                continue
            last[r["module"]] = r
    out: dict[str, str] = {}
    for r in last.values():
        if not r.get("ok"):
            continue
        for d in r.get("decls", ()):
            n = d.get("full_name")
            if n:
                out[n] = norm(d.get("stmt_source"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--new", required=True, help="records.jsonl carrying mathlib at the NEW revision")
    ap.add_argument("--old", required=True, help="records.jsonl carrying mathlib at the OLD revision")
    ap.add_argument("--new-rev", default="db584cd6")
    ap.add_argument("--old-rev", default="fabf563a")
    ap.add_argument("--library", default="mathlib")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    t0 = time.time()
    new, old = load(Path(args.new), args.library), load(Path(args.old), args.library)
    old_by_stmt: dict[str, set[str]] = {}
    for n, st in old.items():
        if st:
            old_by_stmt.setdefault(st, set()).add(n)
    c = Counter()
    renamed_examples: list[tuple[str, str]] = []
    for n, st in new.items():
        if n in old:
            c["identical" if old[n] == st else "restated"] += 1
        elif st and st in old_by_stmt:
            c["renamed"] += 1
            if len(renamed_examples) < 10:
                renamed_examples.append((sorted(old_by_stmt[st])[0], n))
        else:
            c["new"] += 1
    gone = sum(1 for n in old if n not in new)
    n_new = len(new)
    frac = round(c["identical"] / n_new, 6) if n_new else None
    src = f"tools/measure/v5_cross_revision.py {args.old_rev}->{args.new_rev} [m]"
    def row(key: str, measured: Any, target: Any, tol: str, ok: bool | None) -> dict[str, Any]:
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": src,
                "verdict": "pass" if (ok is None or ok) else "fail"}
    ms = [
        row("extract.cross_revision_dup_frac", frac, "report-only (first sight)", "frac", None),
        row("extract.cross_revision_distribution",
            {k: c[k] for k in ("identical", "restated", "renamed", "new")} | {"gone": gone,
             "n_new_rev": n_new, "n_old_rev": len(old)}, "report-only", "count", None),
    ]
    out = {"measurements": ms, "distribution": dict(c), "gone": gone, "n_new_rev": n_new,
           "n_old_rev": len(old), "renamed_examples": renamed_examples,
           "elapsed_s": round(time.time() - t0, 1)}
    Path(args.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"  {args.old_rev}->{args.new_rev}: new-rev decls {n_new}, old-rev {len(old)}: "
          f"identical {c['identical']} restated {c['restated']} renamed {c['renamed']} new {c['new']} "
          f"gone {gone} · dup_frac {frac} · {out['elapsed_s']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
