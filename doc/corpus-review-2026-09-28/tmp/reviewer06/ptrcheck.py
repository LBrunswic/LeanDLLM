"""Reviewer 06 helper: cross-check every pointer occurrence against the elaborator's references.

Match the model view against the source (pointers as capture groups), take each pointer's source
span, and look for an .ilean reference (atlas.sqlite `ref`) of the same stream that STARTS at that
span with const == deps[j]. Report pointers with no such reference (decided by the v2 text rules),
and first-piece references with no pointer. Read-only.
"""
import json, re, sqlite3, sys
sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/reviewer06")
from fidelity import build

D = "/data/scmd/scratch/v5c-review/dossiers"
c = sqlite3.connect("file:/data/scmd/shards/corpus_v5c/atlas.sqlite?mode=ro", uri=True)

for arg in sys.argv[1:]:
    i = int(arg)
    d = json.load(open(f"{D}/row_{i}.json"))
    deps = [s["premise"] for s in d["slots"]]
    refs = list(c.execute('select const, "where", char_start, char_end, first_piece from ref where decl_ord=?', (d["decl_ord"],)))
    print(f"=== row {i} {d['decl']}")
    for name, view, src, flex, where in (("target", d["target_model_view"], d["stmt_source"] or "", True, "statement"),
                                         ("proof", d["proof_model_view"], d["proof_source"] or "", False, "proof")):
        pat, js = build(view, flex)
        if name == "target":
            tail = pat.split(re.escape(d["decl"]), 1)[-1] if view.startswith(d["decl"]) else pat
            m = re.search(tail + r"\s*$", src, re.S)
        else:
            m = re.fullmatch(pat, src, re.S)
        if m is None:
            print(f"  {name}: no match — cannot cross-check")
            continue
        starts = {}
        for const, w, s, e, fp in refs:
            if w == where:
                starts.setdefault(s, []).append((const, e, fp))
        covered = set()
        for g, j in enumerate(js, start=1):
            s, e = m.span(g)
            txt = m.group(g)
            full = deps[j]
            hit = [r for r in starts.get(s, []) if r[0] == full]
            if hit:
                covered.add(s)
            else:
                other = starts.get(s, [])
                print(f"  {name}: P{j} over {txt!r} at [{s},{e}) — NO ilean ref for {full!r} starts here; refs here: {other}; context: {src[max(0,s-25):e+25]!r}")
        for const, w, s, e, fp in refs:
            if w == where and fp == 1 and s not in covered and const != d["decl"]:
                print(f"  {name}: first-piece ref {const!r} at [{s},{e}) text {src[s:e]!r} has NO pointer")
    print("  done")
