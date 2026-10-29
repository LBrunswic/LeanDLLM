"""Follow-up to slot_identity.py: for every slot whose dep is declared in the row's own module but
rendered from another module's same-named record, compare the two records' pp_type and stmt_source.
Also the multi-module slots the row's module does not declare (which copy is imported is unknown
without .ilean's declaring-module field, which scmd/lean/ilean.py:63 discards)."""
import json, pickle, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
sys.path.insert(0, str(Path(__file__).parent))
from scmd.data.shard import ShardReader
from fetch import fetch

TMP = Path("/data/scmd/scratch/v5c-review/tmp/labels")
A = pickle.loads((TMP / "pass_a.pkl").read_bytes())
decls = A["decls"]
ord_key = {}
for name, lst in decls.items():
    for o, mod, priv, pp in lst:
        ord_key[o] = (mod, name)
reader = ShardReader("/data/scmd/shards/corpus_v5c", check_geometry=False)
ords = reader.decl_ords()
deps_by_key = {}
with open("/data/scmd/data/v5c/deps_ilean_v5c.jsonl") as fh:
    for line in fh:
        for d in json.loads(line)["decls"]:
            deps_by_key[(d["module"], d["full_name"])] = d["deps"]
first_pp = {}
for name, lst in decls.items():
    for o, mod, priv, pp in lst:
        if pp:
            first_pp[name] = (o, mod, priv); break
pairs = []   # (row, dep, rendered_ord, own_ords, kind)
for i, o in enumerate(ords):
    mod, name = ord_key[int(o)]
    for d in deps_by_key[(mod, name)]:
        fp = first_pp.get(d)
        if fp is None: continue
        lst = decls[d]
        own = [x for x in lst if x[1] == mod]
        if own and fp[1] != mod:
            pairs.append((i, d, fp[0], [x[0] for x in own], "own_elsewhere"))
        elif not own and len({x[1] for x in lst}) > 1:
            pairs.append((i, d, fp[0], [x[0] for x in lst if x[0] != fp[0]], "not_own_multi"))
need = set()
for p in pairs:
    need.add(p[2]); need.update(p[3])
got = fetch(need, keys=("full_name", "module", "stmt_source", "pp_type", "is_private", "keyword"))
norm = lambda s: " ".join((s or "").split())
c = Counter(); ex = defaultdict(list)
rows_diff = set()
for i, d, ro, owns, kind in pairs:
    r = got[ro]
    same_pp = any(norm(got[x].get("pp_type")) == norm(r.get("pp_type")) for x in owns if got[x].get("pp_type"))
    same_src = any(norm(got[x].get("stmt_source")) == norm(r.get("stmt_source")) for x in owns)
    c[(kind, "same_pp" if same_pp else "diff_pp", "same_src" if same_src else "diff_src")] += 1
    if not same_pp and kind == "own_elsewhere":
        rows_diff.add(i)
    if not same_pp and len(ex[kind]) < 6:
        x = owns[0]
        ex[kind].append({"row": i, "dep": d, "rendered_from": r.get("module"), "rendered_pp": (r.get("pp_type") or "")[:300],
                         "own_module": got[x].get("module"), "own_pp": (got[x].get("pp_type") or "")[:300],
                         "own_private": got[x].get("is_private")})
print({" / ".join(k): v for k, v in c.items()})
print("rows with an own-module slot rendered from a DIFFERENT statement:", len(rows_diff))
(TMP / "slot_identity2.json").write_text(json.dumps({"counts": {" / ".join(k): v for k, v in c.items()},
    "rows_own_elsewhere_diff_pp": len(rows_diff), "examples": ex}, indent=1, ensure_ascii=False))
for k, v in ex.items():
    for e in v[:4]:
        print(json.dumps(e, ensure_ascii=False)[:900])
