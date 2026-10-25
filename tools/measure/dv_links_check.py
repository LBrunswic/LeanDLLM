"""Does a `scmd-links/1` sidecar made over one release hold for another? (A6 on v6b, WP-P4.)

scmd-bench's links sidecar (V-3/V-4: each served proof's `this` binders and `where`/`let rec` helpers,
linked to their uses) was released over the v6a release only. It is keyed `(c, row)` — `row` the line
of `text/rows.jsonl`, aligned with the kernel rows — and every offset is a code point of that row's
SERVED proof (`rows.jsonl`'s `proof`). The view builder checks only the sidecar file's sha256
(`scmd.data.view.build2.load_local_links`; view code, frozen for v6b), so pointing A6's v6b spec at the
v6a file would apply v6a positions to v6b proofs WITHOUT any check wherever the two differ.

This check is what makes the reuse safe or refuses it. Same `database_id` as the target release: the
sidecar was made over it, nothing to compare. Otherwise both `text/rows.jsonl` are read in lockstep:
every line must carry the same `c` at the same `row` (else the key itself does not transfer), and a
row whose served proof DIFFERS between the releases is a VIOLATION when the sidecar lists it or either
proof mentions `this` or a helper (`where` / `let rec`) — a row the sidecar would have listed. Lines
byte-identical in the two files are not parsed. `--limit` reads the first N lines only, for a wiring
check, and can never return `transfers`.

    python tools/measure/dv_links_check.py --links /data/scmd-bench/releases/v6a-59a84fd0825ec6e1-links \\
        --release /data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da --out <dir>/links_check.json

Exit 0 when the sidecar transfers; 1, with a named refusal, otherwise (the JSON is written either way).
"""
from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
from pathlib import Path
from typing import Any

#: what makes a changed row one the sidecar would have to know about (the sidecar's own selection: a
#: `this` binder, a `this` token or a helper)
THIS_RE = re.compile(r"(?<![\w.'])this(?![\w'])")
HELPER_RE = re.compile(r"(?m)^\s*where\b|\blet\s+rec\b")
EXAMPLES = 20


def _db_id(release: Path) -> str:
    return str(json.loads((release / "MANIFEST.json").read_text(encoding="utf-8"))["database_id"])


def _mentions(proof: Any) -> bool:
    p = str(proof or "")
    return bool(THIS_RE.search(p) or HELPER_RE.search(p))


def check(links: str | Path, release: str | Path, *, limit: int = 0) -> dict[str, Any]:
    links, release = Path(links), Path(release)
    lman = json.loads((links / "MANIFEST.json").read_text(encoding="utf-8"))
    src_db, tgt_db = str(lman["database_id"]), _db_id(release)
    rec: dict[str, Any] = {"links": str(links), "links_database_id": src_db,
                           "links_jsonl_sha256": lman.get("links_jsonl_sha256"),
                           "release": str(release), "release_database_id": tgt_db, "limit": int(limit)}
    if src_db == tgt_db:
        return {**rec, "verdict": "same_database", "transfers": True}
    src_release = Path(str(lman["release"]))
    if _db_id(src_release) != src_db:
        raise SystemExit(f"dv_links_check: the sidecar's release {src_release} is not database {src_db[:16]}")
    side: dict[int, int] = {}
    with open(links / "links.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                o = json.loads(line)
                side[int(o["row"])] = int(o["c"])
    n = same = differs = other = 0
    misaligned: list[list[Any]] = []
    violations: list[list[Any]] = []
    side_c_moved = 0
    with open(src_release / "text" / "rows.jsonl", "rb") as fa, open(release / "text" / "rows.jsonl", "rb") as fb:
        pairs = itertools.zip_longest(fa, fb)
        if limit:
            pairs = itertools.islice(pairs, int(limit))
        for i, (la, lb) in enumerate(pairs):
            n += 1
            if la is None or lb is None:
                misaligned.append([i, "one release has fewer rows"])
                break
            if la == lb:
                same += 1
                continue
            a, b = json.loads(la), json.loads(lb)
            if int(a["c"]) != int(b["c"]) or int(a.get("row", i)) != int(b.get("row", i)):
                if len(misaligned) < EXAMPLES:
                    misaligned.append([i, int(a["c"]), int(b["c"])])
                continue
            if i in side and side[i] != int(b["c"]):
                side_c_moved += 1
            if a.get("proof") == b.get("proof"):
                other += 1
                continue
            differs += 1
            if i in side or _mentions(a.get("proof")) or _mentions(b.get("proof")):
                violations.append([i, int(b["c"]), str(b.get("module", "")), i in side])
    full = not limit
    transfers = full and not misaligned and not violations and not side_c_moved
    return {**rec, "rows_read": n, "rows_identical": same, "rows_other_field_differs": other,
            "rows_proof_differs": differs, "sidecar_rows": len(side), "sidecar_c_moved": side_c_moved,
            "misaligned": misaligned[:EXAMPLES], "n_violations": len(violations),
            "violations": violations[:200],
            "verdict": ("partial (--limit): never a transfer" if not full else
                        "transfers" if transfers else "does_not_transfer"),
            "transfers": transfers}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--links", required=True, help="the sidecar directory (MANIFEST.json, links.jsonl)")
    ap.add_argument("--release", required=True, help="the release the view is built from")
    ap.add_argument("--limit", type=int, default=0, help="first N rows only (wiring; never `transfers`)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    doc = check(a.links, a.release, limit=a.limit)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    if doc["transfers"]:
        print(f"the links sidecar transfers to {doc['release_database_id'][:16]} ({doc['verdict']}) -> {out}")
        return 0
    if a.limit:
        print(f"--limit {a.limit}: {doc['n_violations']} violations, {len(doc['misaligned'])} misaligned in the "
              f"rows read; a partial read is never a transfer -> {out}", file=sys.stderr)
        return 1
    print(f"REFUSED — the links sidecar over {doc['links_database_id'][:16]} does not transfer to "
          f"{doc['release_database_id'][:16]}: {doc['n_violations']} rows the sidecar keys (or would) have a "
          f"different served proof, {len(doc['misaligned'])} rows are misaligned, {doc['sidecar_c_moved']} "
          f"sidecar rows changed constant. A v6b sidecar from scmd-bench (tools/links_sidecar.py at 627f392 "
          f"over {doc['release']}) is owed, and the A6 spec's [fields] local_links moves to it. Rows: {out}",
          file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
