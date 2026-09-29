"""Random sample of text-rule proof pointers (not `rfl`) with context, for a by-hand verdict."""
import json, pickle, random, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c"); sys.path.insert(0, str(Path(__file__).parent))
from scmd.data.shard import ShardReader
from scmd.tok.pure import PureTokenizer
import pass_b3 as B
from fetch import fetch
TMP = Path("/data/scmd/scratch/v5c-review/tmp/labels")
a = np.load(TMP / "pass_b_full_v3_rows.npy")
rows_tr = [int(r) for r in a[a[:, 6] > 0][:, 0]]
rng = random.Random(7)
pick = sorted(rng.sample(rows_tr, 400))
reader = ShardReader(B.SHARD, check_geometry=False); ords = reader.decl_ords()
want = {int(ords[i]): i for i in pick}
recs = fetch(set(want), keys=("full_name", "module", "stmt_source", "proof_source", "file", "char_start"))
idx = pickle.loads((TMP / "occ_deps_index.pkl").read_bytes())
tok = PureTokenizer.from_artifact("ms16k"); V = 16384
fo, fd = open(B.OCC, "rb"), open(B.DEPS, "rb")
out = []
for o, i in sorted(want.items()):
    d = recs[o]; mod, name = d.get("module") or d["_line_module"], d["full_name"]
    fo.seek(idx["occ"][(mod, name)]); occ = json.loads(fo.readline())
    fd.seek(idx["deps"][mod]); deps = next(x["deps"] for x in json.loads(fd.readline())["decls"] if x["full_name"] == name)
    T = d["proof_source"]
    segs, ptrs = B.split_marked(B.decode_marked(reader.example(i)["proof"], V, tok))
    ok, spans, why = B.align(T, segs, ptrs, deps)
    refs = {(B.norm_start(T, int(x)), int(y)) for x, y, _c in occ["refs"]}
    for j, s, e, at in spans:
        ps = s + 1 if at else s
        if (ps, e) in refs or T[ps:e] == "rfl":
            continue
        out.append({"row": i, "decl": name, "written": T[ps:e], "dep": deps[j],
                    "ctx": T[max(0, ps - 90):ps] + "⟦" + T[ps:e] + "⟧" + T[e:e + 40],
                    "stmt": (d.get("stmt_source") or "")[:160]})
rng.shuffle(out)
(TMP / "textrule_sample.json").write_text(json.dumps(out[:80], indent=1, ensure_ascii=False))
for k, e in enumerate(out[:80]):
    print(k, e["row"], repr(e["written"]), "->", e["dep"], "| STMT:", repr(e["stmt"][:110]))
    print("     ", repr(e["ctx"]))
