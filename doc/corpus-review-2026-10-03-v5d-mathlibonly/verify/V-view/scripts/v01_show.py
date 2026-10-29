"""Print one shard row's decoded target and proof (view decoder), by declaration name."""
import json, sys
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
import numpy as np
from scmd.data.shard import ShardReader
from scmd.data.view.decode import decode_stream
from scmd.tok.pure import PureTokenizer
SH = "/data/scmd/scratch/v5d/ml-review/lanes/view/shard"
O = "/data/scmd/scratch/v5d/ml-review/verify/V-view/out"
r = ShardReader(SH); V = r.manifest.geometry.vocab_size
tok = PureTokenizer.from_artifact("ms16k")
want = sys.argv[1:]
rows = [i for i, d in enumerate(r.decls) if d in want or str(i) in want]
need = set()
for i in rows: need.update(r.example(i)["gold"])
parts = {}
for k, line in enumerate(open(f"{O}/consts.jsonl", encoding="utf-8")):
    if k in need: parts[k] = tuple(tuple(p) for p in json.loads(line)[2])
for i in rows:
    ex = r.example(i)
    for part in ("target", "proof"):
        d = decode_stream(ex[part], ex["gold"], V, tok, lambda c: parts[c])
        print(f"== shard row {i} {ex['decl']} [{part}]\n{d.text}\n")
