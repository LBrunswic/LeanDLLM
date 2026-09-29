"""Peek at a shard row's raw token pieces (reviewer00 scratch). Usage: peek.py ROW [stream]"""
import sys, json
from pathlib import Path
from scmd.data.shard import ShardReader
from scmd.tok.pure import PureTokenizer
SHARD = Path("/data/scmd/shards/corpus_v5c")
r = ShardReader(SHARD, check_geometry=False)
V = r.manifest.geometry.vocab_size
tok = PureTokenizer.from_artifact("ms16k")
i = int(sys.argv[1]); streams = sys.argv[2:] or ["target", "proof"]
ex = r.example(i)
print("decl", ex["decl"], "ord", ex["decl_ord"], "n_prem", len(ex["premises"]))
for s in streams:
    ids = ex["premises"][int(s[4:])] if s.startswith("slot") else ex[s]
    pieces = []
    for x in ids:
        x = int(x)
        pieces.append(f"<P{x-V}>" if x >= V else tok.decode_codec([x]))
    print(s, len(ids), "|".join(pieces))
