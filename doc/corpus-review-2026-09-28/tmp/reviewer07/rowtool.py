"""Reviewer 07 helper: print the .ilean refs of a dossier row, with source spans and BASE membership.

Read-only. Usage: python rowtool.py <row> [--slots]
"""
import json
import re
import sqlite3
import sys

row = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
deps = [s["premise"] for s in d["slots"]]
con = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
refs = con.execute('select "where", const, char_start, char_end, first_piece, source from ref '
                   'where decl_ord=? order by "where" desc, char_start', (d["decl_ord"],)).fetchall()
stmt = d["stmt_source"] or ""
proof = d["proof_source"] or ""
print(f"row {row} decl {d['decl']} ord {d['decl_ord']} n_deps {len(deps)}")
print("deps:")
for j, n in enumerate(deps):
    s = d["slots"][j]
    print(f"  P{j:<3} {n}  [{s['pointed_by'] or 'NOTHING'}] src={s['type_source']} kw={s['premise_keyword']} "
          f"tok={s['slot_tokens']}{' TRUNC' if s['truncated_at_lp'] else ''} nrec={s['n_records_with_this_name']}")
print(f"refs ({len(refs)}):")
seen = set()
for w, c, a, b, fp, src in refs:
    text = (stmt if w == "statement" else proof)[a:b]
    j = deps.index(c) if c in deps else None
    flag = f"P{j}" if j is not None else "NOT-IN-BASE"
    print(f"  {w[:4]} [{a:>5},{b:>5}) fp={fp} {src:5} {flag:12} {c}   <- {text!r}")
    seen.add(c)
print("deps with no ref:", [n for n in deps if n not in seen])
# identifiers still spelled in model views
ID = re.compile(r"(?<![\w.'])(@?[A-Za-z_Ͱ-Ͽἀ-῿℀-⅏][\w.'₀-ₜ!?₀-₉]*)")
for k in ("target_model_view", "proof_model_view"):
    v = re.sub(r"⟦P\d+⟧", " PTR ", d[k])
    ids = sorted(set(m.group(1) for m in ID.finditer(v)))
    print(k, "identifiers:", ids)
if "--slots" in sys.argv:
    for s in d["slots"]:
        print(f"--- P{s['j']} {s['premise']}")
        print("   ", s["slot_text"])
