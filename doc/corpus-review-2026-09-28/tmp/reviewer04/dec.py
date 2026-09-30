"""Decode a shard row's target/proof with hidden names: dec.py ROW [ROW...]"""
import json, sys
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader
from scmd.tok.pure import PureTokenizer
from scmd.tok.corpus import load_deps_by_module
import numpy as np
SH = "/data/scmd/shards/corpus_v5c"
rows = [int(x) for x in sys.argv[1:]]
atlas = json.load(open(f"{SH}/atlas.json")); z = np.load(f"{SH}/atlas.npz")
modtab = atlas["tables"]["module"]
names = open(f"{SH}/decls.txt", encoding="utf-8").read().split("\n")
keys = {(modtab[int(z["module"][i])], names[i]): i for i in rows}
deps = {}
with open("/data/scmd/data/v5c/deps_ilean_v5c.jsonl", encoding="utf-8") as fh:
    for line in fh:
        if not any(names[i] in line for i in rows):
            continue
        rec = json.loads(line); mod = rec.get("module") or ""
        for r in rec.get("decls") or ():
            k = (str(r.get("module") or mod), r["full_name"])
            if k in keys:
                deps[keys[k]] = r.get("deps") or []
rd = ShardReader(SH, check_geometry=False); V = rd.manifest.geometry.vocab_size
tok = PureTokenizer.from_artifact("ms16k")
def dec(ids, nm=None):
    parts, run = [], []
    for x in ids:
        x = int(x)
        if x >= V:
            if run: parts.append(tok.decode_codec(run)); run = []
            j = x - V
            parts.append(f"⟦P{j}⟧" if nm is None else f"⟦P{j}={nm[j] if j < len(nm) else '?'}⟧")
        else:
            run.append(x)
    if run: parts.append(tok.decode_codec(run))
    return tok.codec.decode("".join(parts))
for i in rows:
    ex = rd.example(i)
    print("=" * 30, i, names[i], "| module", modtab[int(z["module"][i])])
    print("TARGET:", dec(ex["target"], deps.get(i)))
    print("PROOF:\n" + dec(ex["proof"], deps.get(i)))
