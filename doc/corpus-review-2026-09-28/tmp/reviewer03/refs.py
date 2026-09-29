"""Reviewer 03 helper: print a sampled row's .ilean references (atlas.sqlite `ref`) against its
stmt_source / proof_source, plus selected atlas columns. Read-only.

usage: python refs.py <row>
"""
import json, sqlite3, sys

row = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
c = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
cols = ["decl", "n_deps", "n_premises", "n_gold_unpointed", "n_literal_outside_base",
        "n_resolved_outside_base", "n_thm_outside_base", "n_dot_on_local", "n_ambient",
        "n_prem_occ_non_term", "n_prem_occ_src", "n_unresolved", "is_degenerate", "row_dup_rank",
        "n_rows_same_name", "is_term_mode", "n_shadowed", "n_ambiguous", "join_mode"]
r = c.execute(f"select {','.join(cols)} from rows where row=?", (row,)).fetchone()
print("atlas:", dict(zip(cols, r)))
do = d["decl_ord"]
st = d["stmt_source"] or ""
pf = d["proof_source"] or ""
deps = [s["premise"] for s in d["slots"]]
print("decl_ord", do, "deps", len(deps))
for (const, where, a, b, fp, src) in c.execute(
        "select const, \"where\", char_start, char_end, first_piece, source from ref where decl_ord=? "
        "order by \"where\" desc, char_start", (do,)):
    text = (st if where == "statement" else pf)[a:b]
    j = deps.index(const) if const in deps else None
    print(f"  {where:9s} [{a:5d},{b:5d}) fp={fp} src={src} slot={j!s:4s} {const:60s} text={text!r}")
