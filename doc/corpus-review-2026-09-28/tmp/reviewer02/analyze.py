"""Per-row analysis aid for hand review (reviewer02). Read-only.
usage: analyze.py ROW [--slots] [--full]
"""
import json, sys, sqlite3, re, difflib
from pathlib import Path
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.premise import from_source_with_map, _from_source

D = Path("/data/scmd/scratch/v5c-review/dossiers")
IDX = json.load(open("/data/scmd/scratch/v5c-review/tmp/reviewer02/name_index.json"))
con = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)

def refs(ordn):
    return con.execute('select const, "where", char_start, char_end, first_piece from ref where decl_ord=? order by "where" desc, char_start', (ordn,)).fetchall()

row = int(sys.argv[1]); show_slots = "--slots" in sys.argv; full = "--full" in sys.argv
d = json.loads((D / f"row_{row}.json").read_text())
deps = [s["premise"] for s in d["slots"]]
print(f"ROW {row} decl={d['decl']} ord={d['decl_ord']} role={d['role']} slots={d['n_slots']} deps_match={d['deps_match_slots']}")
print("source:", {k: d['source'][k] for k in ('module','file','keyword','decl_start','decl_end','opens','prefix_source','is_private')})
a = d["atlas"]
print("atlas:", {k: a[k] for k in ('split_file','split_temporal','split_novel_premises','is_degenerate','row_dup_rank','n_rows_same_name','n_gold_unpointed','n_literal_outside_base','n_resolved_outside_base','n_thm_outside_base','type_truncated')})
print("pointed target", d["pointed_by_target"], "proof", d["pointed_by_proof"], "unpointed", d["unpointed_slots"])
R = refs(d["decl_ord"])
stmt, prf = d["stmt_source"] or "", d["proof_source"] or ""
print(f"\n-- {len(R)} ilean refs (fp=1 first piece / 0 field-or-label); [j] = index in deps, '-' = NOT in deps")
fp_missing = []
for c, w, s, e, fp in R:
    txt = stmt if w == "statement" else prf
    j = deps.index(c) if c in deps else None
    if fp and j is None:
        fp_missing.append((w, c, txt[s:e]))
    print(f"  {w[:4]} {s:5d}-{e:<5d} fp={fp} [{j if j is not None else '-'}] {c}  | {txt[s:e]!r}")
print("\nFIRST-PIECE REFS NOT IN DEPS:", fp_missing or "none")
refd = {c for c, w, s, e, fp in R if fp}
print("DEPS NOT REFERENCED (fp=1) by stmt/proof:", [ (j,x) for j,x in enumerate(deps) if x not in refd] or "none")
fieldc = sorted({(c, (stmt if w=='statement' else prf)[s:e], w) for c, w, s, e, fp in R if not fp})
print("FIELD/LABEL REFS (fp=0):", fieldc or "none")

def rebuild(txt, which, keep=lambda c: True):
    out, pos = [], 0
    rr = sorted([(s, e, c) for c, w, s, e, fp in R if w == which and fp and c in deps])
    for s, e, c in rr:
        if s < pos: continue
        out.append(txt[pos:s]); out.append(f"⟦P{deps.index(c)}={c}⟧"); pos = e
    out.append(txt[pos:])
    return "".join(out)

exp_proof = rebuild(prf, "proof")
if exp_proof == d["proof_annotated"]:
    print("\nPROOF: decoded annotated proof == proof_source with every fp=1 ilean ref (in deps) pointed. EXACT MATCH")
else:
    print("\nPROOF: MISMATCH vs expected (expected=proof_source with fp refs pointed):")
    for l in difflib.unified_diff(exp_proof.splitlines(), d["proof_annotated"].splitlines(), "expected", "shard", lineterm="", n=1):
        print("   ", l)
# target
try:
    want, m = from_source_with_map(d["decl"], stmt)
    rr = sorted([(s, e, c) for c, w, s, e, fp in R if w == "statement" and fp and c in deps])
    # map to target coordinates
    out, pos = [], 0
    for s, e, c in rr:
        ts, te = m[s], m[e-1] + 1 if m[e-1] >= 0 else -1
        if ts < 0 or te < 0 or ts < pos: 
            print("   (ref not mappable into target:", c, stmt[s:e], ")"); continue
        out.append(want[pos:ts]); out.append(f"⟦P{deps.index(c)}={c}⟧"); pos = te
    out.append(want[pos:])
    exp_t = "".join(out)
    if exp_t == d["target_annotated"]:
        print("TARGET: decoded annotated target == _from_source(stmt) with fp refs pointed. EXACT MATCH")
    else:
        print("TARGET: MISMATCH")
        print("   expected:", exp_t)
        print("   shard   :", d["target_annotated"])
except Exception as ex:
    print("TARGET map failed:", ex)
print("target begins with own name:", d["target_model_view"].startswith(d["decl"] + " ") or d["target_model_view"] == d["decl"])
# comments / suspicious text in streams
for nm, t in (("target", d["target_model_view"]), ("proof", d["proof_model_view"])):
    hits = [m_.group(0) for m_ in re.finditer(r"--[^\n]*|/-.*?-/", t, re.S)]
    if hits: print(f"COMMENT-LIKE in {nm}:", hits)
print("\n-- slots")
for s in d["slots"]:
    j, p = s["j"], s["premise"]
    t = s["slot_text"]
    flags = []
    if re.search(r"(^|\s):=(\s|$)", t): flags.append(":=")
    if re.search(r"(^|\s)where(\s|$)", t): flags.append("where")
    if re.search(r"(^|[\s(])by(\s|$)", t): flags.append("by")
    if "--" in t or "/-" in t: flags.append("COMMENT")
    if s["truncated_at_lp"]: flags.append("TRUNC")
    recs = IDX.get(p, [])
    first = next((r for r in recs if r["has_pp"]), None)
    nref = None
    if first and s["type_source"] == "record":
        rr = refs(first["ord"])
        st = [x for x in rr if x[1] == "statement"]
        nref = (len(st), len({x[0] for x in st}), len({x[0] for x in st if x[4]}))
        # expected slot text
        exp = _from_source(p, first["stmt_source"])[len(p):].strip()
        if exp != t.strip():
            flags.append("SLOT!=_from_source(first)")
    mods = sorted({r["module"] for r in recs})
    print(f" [{j}] {p} ptd={s['pointed_by'] or 'NONE'} {s['slot_tokens']}tok src={s['type_source']} kw={s['premise_keyword']} nrec={len(recs)} mods={mods[:3]}{'...' if len(mods)>3 else ''} stmt_refs(total,distinct,distinct_fp)={nref} {' '.join(flags)}")
    if show_slots:
        print("      ", t[:600])
