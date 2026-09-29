"""For each batch row: per slot j, pointers in target/proof vs .ilean first-piece refs to deps[j]."""
import json, sqlite3, sys
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader
import numpy as np
SH = "/data/scmd/shards/corpus_v5c"
rows = [int(x) for x in open("/data/scmd/scratch/v5c-review/batches/batch_04.txt").read().split()]
rd = ShardReader(SH, check_geometry=False); V = rd.manifest.geometry.vocab_size
c = sqlite3.connect(f"file:{SH}/atlas.sqlite?mode=ro", uri=True)
for i in rows:
    d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{i}.json"))
    deps = [s["premise"] for s in d["slots"]]
    ex = rd.example(i)
    t = np.asarray(ex["target"], dtype=np.int64); p = np.asarray(ex["proof"], dtype=np.int64)
    bad = []
    for j, dep in enumerate(deps):
        nt, np_ = int((t == V + j).sum()), int((p == V + j).sum())
        rt = c.execute('select count(*) from ref where decl_ord=? and const=? and "where"=? and first_piece=1', (d["decl_ord"], dep, "statement")).fetchone()[0]
        rp = c.execute('select count(*) from ref where decl_ord=? and const=? and "where"=? and first_piece=1', (d["decl_ord"], dep, "proof")).fetchone()[0]
        if nt != rt or np_ != rp:
            bad.append((j, dep, f"tgt ptr {nt} ref {rt}", f"proof ptr {np_} ref {rp}"))
    # refs (fp=1) to constants that are not deps
    nd = c.execute('select const, "where", count(*) from ref where decl_ord=? and first_piece=1 group by const, "where"', (d["decl_ord"],)).fetchall()
    notdep = [(k, w, n) for k, w, n in nd if k not in deps]
    print(i, d["decl"][-60:], "| mismatches:", bad, "| fp1 refs not in deps:", notdep)
