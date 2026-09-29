"""Pass G (labels lane): WHY are the 11,890 unpointed gold slots (`v5c.unpointed_gold_frac` 0.001568)
unpointed? For each row with n_gold_unpointed > 0, classify each unpointed slot by the positions of
its .ilean references (proof + target): all label-like (field labels / named args), cont-only, etc."""
import json, pickle, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c"); sys.path.insert(0, str(Path(__file__).parent))
from scmd.data.shard import ShardReader
from scmd.data.build import target_text
from scmd.tok.align import _is_binding_before_assign
import pass_b3 as B
from fetch import fetch
TMP = Path("/data/scmd/scratch/v5c-review/tmp/labels")
z = np.load("/data/scmd/shards/corpus_v5c/atlas.npz")
reader = ShardReader(B.SHARD, check_geometry=False); ords = reader.decl_ords(); V = 16384
rows = [int(i) for i in np.flatnonzero(z["n_gold_unpointed"] > 0)]
want = {int(ords[i]): i for i in rows}
recs = fetch(set(want), keys=("full_name", "module", "stmt_source", "proof_source", "pp_type"))
idx = pickle.loads((TMP / "occ_deps_index.pkl").read_bytes())
fo, fd = open(B.OCC, "rb"), open(B.DEPS, "rb")
c = Counter(); top = defaultdict(Counter); ex = defaultdict(list)
for o, i in sorted(want.items()):
    d = recs[o]; mod, name = d.get("module") or d["_line_module"], d["full_name"]
    fo.seek(idx["occ"][(mod, name)]); occ = json.loads(fo.readline())
    fd.seek(idx["deps"][mod]); deps = next(x["deps"] for x in json.loads(fd.readline())["decls"] if x["full_name"] == name)
    ex_ = reader.example(i)
    pointed = {int(t) - V for t in ex_["proof"] if t >= V} | {int(t) - V for t in ex_["target"] if t >= V}
    T = d["proof_source"]; tgt = target_text(d)
    pcont = set(occ.get("proof_cont") or ()); plab = set(occ.get("proof_label") or ()); tcont = set(occ.get("target_cont") or ())
    for j, dep in enumerate(deps):
        if j in pointed:
            continue
        c["unpointed_slots"] += 1
        kinds = []
        for k, (a, b, cst) in enumerate(occ.get("refs") or ()):
            if cst != dep: continue
            if k in pcont: kinds.append("proof_cont"); continue
            if k in plab: kinds.append("proof_caselabel"); continue
            ns = B.norm_start(T, a)
            kinds.append("proof_build_guard" if _is_binding_before_assign(T, ns, b) else ("proof_label_like" if B.label_like(T, ns, b) else "proof_other"))
        for k, (a, b, cst) in enumerate(occ.get("target_refs") or ()):
            if cst != dep: continue
            kinds.append("target_cont" if k in tcont else "target_other")
        key = "+".join(sorted(set(kinds))) or "NO_REF"
        c[f"why.{key}"] += 1
        top[key][dep] += 1
        if len(ex[key]) < 5:
            ex[key].append({"row": i, "decl": name, "dep": dep})
out = {"rows": len(rows), "counts": dict(c), "top": {k: v.most_common(12) for k, v in top.items()}, "examples": ex}
(TMP / "pass_g.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(json.dumps(out["counts"], indent=1))
for k, v in out["top"].items(): print(k, v[:8])
