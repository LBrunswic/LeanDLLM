"""Reviewer 03: corpus-wide census of SLOT-rendering defect classes on corpus_v5c. Analysis, not evidence.

Renders every premise the shard's rows cite with the BUILD's own function (`premise_rest(d, pp,
style=SOURCE, stmt_source=src)` from the FIRST record carrying the name and a pp_type — the
`premise_universe` rule, scmd/data/cli.py:159) and classifies the rendered REST by heuristic text
rules. Premises with no record are bank types (HYP) and are counted separately. Weighted by slot
occurrences over the shard's rows ((module, full_name) keys from atlas.sqlite, deps from
deps_ilean_v5c.jsonl, the build's key). Also counts shard rows whose own source writes the export
alias `Coalgebra.comul`/`Coalgebra.counit` (row 7399's finding).

Run from the v5c worktree with PYTHONPATH set. Writes tmp/reviewer03/slot_census.json.
"""
import json, re, sqlite3, sys, time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from scmd.data.premise import premise_rest, SOURCE
from scmd.data.shard import ShardReader

T0 = time.time()
SHARD = "/data/scmd/shards/corpus_v5c"
RECORDS = "/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl"
DEPS = "/data/scmd/data/v5c/deps_ilean_v5c.jsonl"
OUT = Path("/data/scmd/scratch/v5c-review/tmp/reviewer03/slot_census.json")

c = sqlite3.connect(f"file:{SHARD}/atlas.sqlite?mode=ro", uri=True)
keys = {}
for row, mod, decl in c.execute("select row, module_s, decl from rows"):
    keys[(mod or "", decl)] = row
print("rows", len(keys), f"{time.time()-T0:.0f}s", flush=True)

occ = Counter()
matched = 0
with open(DEPS, encoding="utf-8") as fh:
    for line in fh:
        rec = json.loads(line)
        mod = rec.get("module") or ""
        for r in rec.get("decls") or ():
            k = (str(r.get("module") or mod), r["full_name"])
            if k in keys:
                matched += 1
                for d in r.get("deps") or ():
                    occ[d] += 1
print("deps matched rows", matched, "distinct premises", len(occ), "slot occurrences", sum(occ.values()),
      f"{time.time()-T0:.0f}s", flush=True)

reader = ShardReader(SHARD, check_geometry=False)
want_ord = set(int(o) for o in reader.decl_ords())
first = {}
alias_rows = Counter()
ordinal = 0
with open(RECORDS, encoding="utf-8") as fh:
    for line in fh:
        for d in json.loads(line).get("decls") or ():
            n = d.get("full_name")
            if n in occ and n not in first and d.get("pp_type"):
                first[n] = (d["pp_type"], d.get("stmt_source") or "", d.get("keyword") or "")
            if ordinal in want_ord:
                txt = (d.get("stmt_source") or "") + "\n" + (d.get("proof_source") or "")
                for a in ("Coalgebra.comul", "Coalgebra.counit"):
                    if a in txt:
                        alias_rows[a] += 1
                if "Coalgebra.comul" in txt or "Coalgebra.counit" in txt:
                    alias_rows["either"] += 1
            ordinal += 1
print("records", len(first), "alias rows", dict(alias_rows), f"{time.time()-T0:.0f}s", flush=True)

KW = re.compile(r"^\s*(?:(?:private|protected|scoped|local|nonrec|noncomputable|partial|unsafe)\s+)*"
                r"(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom)\b")
OPEN, CLOSE = "([{⟨⦃", ")]}⟩⦄"

def toplevel(r):
    depth = 0; colon = assign = where = alt = False
    i = 0
    while i < len(r):
        ch = r[i]
        if ch in OPEN: depth += 1
        elif ch in CLOSE: depth = max(0, depth - 1)
        elif depth == 0:
            if r.startswith(":=", i): assign = True; i += 2; continue
            if ch == ":": colon = True
            if ch == "|" and (i == 0 or r[i-1] == " ") and (i + 1 < len(r) and r[i+1] == " "): alt = True
            if r.startswith("where", i) and (i == 0 or not (r[i-1].isalnum() or r[i-1] in "_.'")) \
                    and (i + 5 >= len(r) or not (r[i+5].isalnum() or r[i+5] in "_.'")):
                where = True
        i += 1
    return colon, assign, where, alt

DANGLE = re.compile(r"(=>|↦|<\||,|:|\bfun|\|)\s*$")
cls_of = {}
for n, (pp, src, kw) in first.items():
    try:
        r = premise_rest(n, pp, style=SOURCE, stmt_source=src)
    except Exception as exc:  # noqa: BLE001
        cls_of[n] = {"render_error"}; continue
    s = set()
    if not r.strip():
        s.add("empty")
    else:
        if KW.match(r): s.add("keyword_leftover")
        if "--" in r or "/-" in r: s.add("comment_marker")
        colon, assign, where, alt = toplevel(r)
        if not colon and not assign: s.add("no_type_binders_only")
        if assign or where: s.add("body_or_proof")
        if alt: s.add("match_alternative")
        if DANGLE.search(r): s.add("dangling_end")
        if "extends" in r and r.rstrip().endswith(","): s.add("extends_cut")
    if not s: s.add("clean")
    s.add("kw:" + (kw or "?"))
    cls_of[n] = s

no_rec = [n for n in occ if n not in first]
print("rendered", len(cls_of), "bank/no-record premises", len(no_rec), f"{time.time()-T0:.0f}s", flush=True)

prem = Counter(); slot = Counter()
for n, k in occ.items():
    for cl in (cls_of.get(n) or {"bank_or_none"}):
        prem[cl] += 1; slot[cl] += k
# rows affected: second deps pass
rows_aff = Counter()
examples = defaultdict(list)
with open(DEPS, encoding="utf-8") as fh:
    for line in fh:
        rec = json.loads(line)
        mod = rec.get("module") or ""
        for r in rec.get("decls") or ():
            k = (str(r.get("module") or mod), r["full_name"])
            if k in keys:
                hit = set()
                for d in r.get("deps") or ():
                    for cl in (cls_of.get(d) or {"bank_or_none"}):
                        if not cl.startswith("kw:"):
                            hit.add(cl)
                for cl in hit:
                    rows_aff[cl] += 1
top = {}
for cl in ("empty", "keyword_leftover", "comment_marker", "no_type_binders_only", "body_or_proof",
           "match_alternative", "dangling_end", "extends_cut", "render_error"):
    names = sorted((n for n in occ if cl in (cls_of.get(n) or ())), key=lambda n: -occ[n])[:15]
    top[cl] = [(n, occ[n]) for n in names]
out = {"rows": len(keys), "rows_with_deps": matched, "distinct_premises": len(occ),
       "slot_occurrences": sum(occ.values()), "premises_by_class": dict(prem),
       "slot_occurrences_by_class": dict(slot), "rows_affected_by_class": dict(rows_aff),
       "top_premises_by_class": top, "export_alias_rows": dict(alias_rows),
       "seconds": round(time.time() - T0)}
OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps({k: v for k, v in out.items() if k != "top_premises_by_class"}, indent=1, ensure_ascii=False))
for cl, v in top.items():
    print(cl, v[:10])
