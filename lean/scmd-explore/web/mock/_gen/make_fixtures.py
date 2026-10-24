"""Regenerate the explorer's mock fixtures (web/mock/*.json) from the real v6b release.

The fixtures follow the API CONTRACT shapes, so the SPA can be exercised with `?mock=1` before the
Lean server exists. Everything a fixture holds is copied from the release (rows 0..N-1, which are
all in Mathlib.NumberTheory.ADEInequality) except what the release does not carry (view tokens,
assembly, draws, verify), which the mock layer (web/js/api.js) synthesises.

    python3 -I make_fixtures.py [N]        # run on node1; reads only the first N lines of each file

Offsets: every s/e this writes is in CODE POINTS (the release's convention); the SPA indexes text
by code point throughout.
"""
import json, os, sys

R = "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da"
VIEW_CONSTS = "/data/scmd/shards/corpus_v6_ml_view/consts.jsonl"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 8
ROLE = ["pad", "target", "theorem", "definition", "inductive", "class", "ctor", "proj",
        "instance", "axiom", "other"]


def head(path, n):
    out = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            out.append(json.loads(line))
            if len(out) >= n:
                break
    return out


rows = head(f"{R}/rows.jsonl", N)
trows = head(f"{R}/text/rows.jsonl", N)
want = set()
for r in rows:
    want.add(r["const"])
    want.update(r["premises"])
    want.update(c for c, _, _ in r["references"])
    want.update(r["vocabulary"])
# renders are sorted by (c, form): the first rows' constants are near the top
renders = {}
with open(f"{R}/text/renders.jsonl", encoding="utf-8") as f:
    for i, line in enumerate(f):
        d = json.loads(line)
        if d["c"] in want:
            renders[(d["c"], d["form"])] = d
        if i > 4000:
            break
# names/kinds via the view's consts.jsonl (one pass, keeps only what we need)
consts = {}
module_consts = []
with open(VIEW_CONSTS, encoding="utf-8") as f:
    for line in f:
        d = json.loads(line)
        if d["c"] in want or d["module"] == "Mathlib.NumberTheory.ADEInequality":
            consts[d["c"]] = d
            if d["module"] == "Mathlib.NumberTheory.ADEInequality":
                module_consts.append(d)
        if len(consts) >= len(want) + 200 and d["c"] > max(want):
            break
mod = rows[0]["module"]
src = open(f"{R}/text/src/{mod}.lean", encoding="utf-8").read()
decls = {}
with open(f"{R}/text/modules/{mod}.jsonl", encoding="utf-8") as f:
    for line in f:
        d = json.loads(line)
        if d.get("t") == "decl":
            for c in d.get("consts", []):
                decls[c] = d
suff = {}
with open(f"{R}/sufficiency.jsonl", encoding="utf-8") as f:
    names_needed = {r["name"] for r in rows}
    for i, line in enumerate(f):
        d = json.loads(line)
        if d["target"] in names_needed:
            suff[d["target"]] = d
        if len(suff) == len(names_needed) or i > 20000:
            break


def cname(c):
    d = consts.get(c)
    return d["name"] if d else None


def spans_of(rd):
    if not rd:
        return []
    return [{"s": s, "e": e, "kind": k, "c": c, "name": cname(c) if c is not None else None}
            for s, e, k, c, _pos in rd["spans"]]


def kind_of(c):
    d = consts.get(c)
    return d["kind"] if d else None


row_to_view = {r["row"]: i for i, r in enumerate(rows)}   # view example i == row i for these
search = []
for d in module_consts:
    row = next((r["row"] for r in rows if r["const"] == d["c"]), None)
    search.append({"c": d["c"], "name": d["name"], "module": d["module"], "kind": d["kind"],
                   "role": ROLE[d["role"]] if isinstance(d["role"], int) else d["role"],
                   "row": row, "view": row_to_view.get(row)})
for c, d in consts.items():
    if d["module"] != mod:
        search.append({"c": c, "name": d["name"], "module": d["module"], "kind": d["kind"],
                       "role": ROLE[d["role"]] if isinstance(d["role"], int) else d["role"],
                       "row": None, "view": None})
json.dump(search, open(f"{OUT}/consts.json", "w"), ensure_ascii=False, indent=0)

for r, t in zip(rows, trows):
    c = r["const"]
    rd = renders.get((c, t["stmt"])) or renders.get((c, "stmt"))
    sig = renders.get((c, "sig"))
    dec = decls.get(c)
    out = {
        "row": r["row"], "c": c, "name": r["name"], "module": r["module"],
        "status": t["status"], "check": t.get("check"),
        "statement": {"text": rd["text"] if rd else "", "spans": spans_of(rd),
                      "form": t["stmt"]},
        "proof": {"text": t.get("proof") or ""},
        "source": {"module": mod, "text": src,
                   "decl": {"s": dec["s"], "e": dec["e"], "regions": dec["regions"]} if dec else None},
        "premises": [{"c": p, "name": cname(p), "role": "premise", "kind": kind_of(p)}
                     for p in r["premises"]],
        "references": [{"c": x, "name": cname(x), "role": role, "side": side, "kind": kind_of(x)}
                       for x, role, side in r["references"]],
        "vocabulary": [{"c": v, "name": cname(v), "kind": kind_of(v)} for v in r["vocabulary"]],
        "ambient_count": len(r["ambient"]),
        "equations": r["equations"],
        "axioms": r["axioms"],
        "sufficiency": suff.get(r["name"]),
        "exclusion": None,
        "view": row_to_view.get(r["row"]),
        "flags": r["flags"],
        "sizes": r["sizes"],
        "renamed": t.get("renamed"),
    }
    if sig and t["stmt"] != "sig":
        out["sig"] = {"text": sig["text"], "spans": spans_of(sig)}
    json.dump(out, open(f"{OUT}/row-{r['row']}.json", "w"), ensure_ascii=False, indent=1)
    cd = consts.get(c, {})
    json.dump({"c": c, "name": r["name"], "kind": cd.get("kind"), "role": "target",
               "module": r["module"], "zone": "target",
               "statement": out["statement"], "row": r["row"], "view_universe": None,
               "segs": None}, open(f"{OUT}/const-{c}.json", "w"), ensure_ascii=False, indent=1)
print("wrote", len(rows), "rows,", len(search), "search entries,", len(renders), "renders")
