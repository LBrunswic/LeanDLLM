"""Reviewer 06 helper: for a dossier row, list the .ilean references (atlas.sqlite `ref`) of its
declaration, with the source text each covers, and whether the constant is in the row's deps (BASE).
Read-only. Usage: python rowinfo.py <row> [<row> ...]
"""
import json, sqlite3, sys

D = "/data/scmd/scratch/v5c-review/dossiers"
c = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)

for arg in sys.argv[1:]:
    i = int(arg)
    d = json.load(open(f"{D}/row_{i}.json"))
    deps = [s["premise"] for s in d["slots"]]
    stmt = d.get("stmt_source") or ""
    prf = d.get("proof_source") or ""
    print(f"=== row {i} {d['decl']} decl_ord={d['decl_ord']} n_slots={len(deps)}")
    refs = list(c.execute("select const, \"where\", char_start, char_end, first_piece, source from ref "
                          "where decl_ord=? order by \"where\" desc, char_start", (d["decl_ord"],)))
    outside = {}
    for const, where, s, e, fp, src in refs:
        txt = (stmt if where == "statement" else prf)[s:e]
        j = deps.index(const) if const in deps else None
        tag = f"P{j}" if j is not None else ("SELF" if const == d["decl"] else "--NOT-IN-BASE--")
        print(f"  {where:9s} [{s:5d},{e:5d}) fp={fp} {tag:16s} {const!r:60s} text={txt!r}")
        if j is None and const != d["decl"]:
            outside.setdefault(const, set()).add((where, fp))
    print("  -- referenced but not in BASE:")
    for k, v in sorted(outside.items()):
        print("     ", k, sorted(v))
    used = {r[0] for r in refs}
    print("  -- BASE entries with no .ilean reference:", [f"P{j}={n}" for j, n in enumerate(deps) if n not in used])
