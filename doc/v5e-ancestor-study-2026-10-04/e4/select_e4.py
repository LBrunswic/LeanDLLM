"""E4 (v5e ancestor study): the stratified 2,000 rows the opaque check runs on.

Pre-registered 2026-10-04, before any E4 result was seen. Three strata, each a seeded sample
(`random.Random(f"{SEED}:{stratum}")`) of the database's rows, which must use premise rule v3:
  * `definitional` (600): rows whose proof is only `rfl` or `decide`. The proof text is taken after
    `:=` with whitespace collapsed, and it must FULLY match DEFINITIONAL below. The text row's status
    must be `ok`. These are the proofs most likely to need a shown definition's body;
  * `equation_users` (600): rows whose `unfolds` (rule v3) is non-empty. Their proofs rewrite with a
    definition's equation lemmas, so the question is whether the syntactic record covers what the
    kernel needs;
  * `uniform` (800): all rows. Population shares are estimated from this stratum alone.
A row drawn by two strata is probed once and carries both labels.

usage: python3 select_e4.py <database dir> <out select.jsonl>
"""
import collections
import json
import random
import re
import sys
from pathlib import Path

SEED = 20261004
SIZES = {"definitional": 600, "equation_users": 600, "uniform": 800}
DEFINITIONAL = re.compile(r"(by\s+)?(exact\s+)?(rfl|Iff\.rfl|HEq\.rfl|Eq\.refl(\s+\S+)?|decide"
                          r"|with_unfolding_all\s+(rfl|decide))")


def main(db: Path, out: Path) -> None:
    man = json.loads((db / "MANIFEST.json").read_text())
    rule = man["counts"]["examples"]["premise_rule"]
    if rule != "v3":
        raise SystemExit(f"E4 needs premise rule v3, this database is {rule}")
    rows, unfolds = [], set()
    with open(db / "rows.jsonl") as fh:
        for line in fh:
            r = json.loads(line)
            rows.append(r["const"])
            if r.get("unfolds"):
                unfolds.add(r["const"])
    definitional = set()
    with open(db / "text" / "rows.jsonl") as fh:
        for line in fh:
            t = json.loads(line)
            p = t.get("proof")
            if t.get("status") == "ok" and p and p.startswith(":="):
                if DEFINITIONAL.fullmatch(" ".join(p[2:].split())):
                    definitional.add(t["c"])
    pools = {"definitional": sorted(definitional), "equation_users": sorted(unfolds), "uniform": sorted(rows)}
    labels = collections.defaultdict(list)
    for s, k in SIZES.items():
        for c in random.Random(f"{SEED}:{s}").sample(pools[s], min(k, len(pools[s]))):
            labels[c].append(s)
    with open(out, "w") as fh:
        for c in sorted(labels):
            fh.write(json.dumps({"const": c, "strata": sorted(labels[c])}) + "\n")
    print(json.dumps({"database_id": man["database_id"], "premise_rule": rule,
                      "pool_sizes": {s: len(p) for s, p in pools.items()},
                      "drawn": {s: sum(1 for v in labels.values() if s in v) for s in SIZES},
                      "distinct_rows": len(labels), "seed": SEED}))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
