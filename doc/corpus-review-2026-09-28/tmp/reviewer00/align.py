"""Rebuild the expected pointer view of target/proof from the source + ilean refs, diff against the shard view.
reviewer00 scratch. Usage: align.py ROW"""
import json, sqlite3, sys, difflib, re
i = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{i}.json"))
deps = [s["premise"] for s in d["slots"]]
c = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)
refs = c.execute('select const, "where", char_start, char_end, first_piece from ref where decl_ord=?', (d["decl_ord"],)).fetchall()
def expected(src, where):
    spans = sorted((a, b, const) for const, w, a, b, fp in refs if w == where and fp == 1 and const in deps)
    out, at = [], 0
    for a, b, const in spans:
        if a < at: continue
        out.append(src[at:a]); out.append(f"⟦P{deps.index(const)}⟧"); at = b
    out.append(src[at:]); return "".join(out)
def ws(s): return re.sub(r"\s+", " ", s).strip()
# proof
ep = expected(d["proof_source"] or "", "proof")
mp = d["proof_model_view"]
print("PROOF equal:", ep == mp)
if ep != mp:
    sm = difflib.SequenceMatcher(None, ep, mp, autojunk=False)
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op != "equal":
            print(f"  {op:8s} src[{a1}:{a2}]={ep[a1:a2]!r:60.60s} -> view[{b1}:{b2}]={mp[b1:b2]!r:60.60s}  ctx={ep[max(0,a1-40):a2+20]!r}")
# target
import sys as _s; _s.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.premise import _from_source
et = ws(_from_source(d["decl"], expected(d["stmt_source"] or "", "statement")))
mt = ws(d["target_model_view"])
print("TARGET (whitespace-flattened) diff:")
sm = difflib.SequenceMatcher(None, et, mt, autojunk=False)
for op, a1, a2, b1, b2 in sm.get_opcodes():
    if op != "equal":
        print(f"  {op:8s} src={et[a1:a2]!r:70.70s} -> view={mt[b1:b2]!r:70.70s}")
# pointer counts
pv = [int(x) for x in re.findall(r"⟦P(\d+)⟧", mp)]; pe = [int(x) for x in re.findall(r"⟦P(\d+)⟧", ep)]
print("proof pointers view", len(pv), "expected", len(pe))
