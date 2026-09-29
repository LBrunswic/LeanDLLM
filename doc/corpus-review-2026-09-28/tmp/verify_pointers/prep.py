"""verify_pointers / prep: join every corpus_v5c row to its own record and deps, written in chunks.

Independent re-derivation (adversarial verifier). Reads only:
  * the shard's decl ordinals + decls.txt + atlas.npz (module/library/role),
  * /data/scmd/data/v5c/deps_ilean_v5c.jsonl   (the build's deps, keyed (module, full_name)),
  * /data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl  (ordinal = index over EVERY decl of every line).
Writes /data/scmd/scratch/v5c-review/tmp/verify_pointers/rows/chunk_KK.pkl
"""
import json, pickle, sys, time
from pathlib import Path
import numpy as np

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader

SH = Path("/data/scmd/shards/corpus_v5c")
REC = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
DEPS = Path("/data/scmd/data/v5c/deps_ilean_v5c.jsonl")
OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_pointers/rows")
OUT.mkdir(parents=True, exist_ok=True)
NCHUNK = 48

t0 = time.time()
rd = ShardReader(SH, check_geometry=False)
ords = rd.decl_ords()
names = rd.decls
atlas = json.load(open(SH / "atlas.json"))
z = np.load(SH / "atlas.npz")
modtab = atlas["tables"]["module"]
libtab = atlas["tables"]["library"]
mods = [modtab[int(x)] for x in z["module"]]
libs = [libtab[int(x)] for x in z["library"]]
roles = z["role"].astype(int).tolist()
n = len(ords)
row_of_ord = {int(o): i for i, o in enumerate(ords)}
print("rows", n, "t", round(time.time() - t0, 1), flush=True)

# deps for exactly the rows' keys
need = {(mods[i], names[i]): i for i in range(n)}
deps_of = [None] * n
dup_disagree = 0
with DEPS.open(encoding="utf-8") as fh:
    for line in fh:
        rec = json.loads(line)
        mod = rec.get("module") or ""
        for r in rec.get("decls") or ():
            key = (str(r.get("module") or mod), r["full_name"])
            i = need.get(key)
            if i is None:
                continue
            d = list(r.get("deps") or ())
            if deps_of[i] is not None and deps_of[i] != d:
                dup_disagree += 1
            deps_of[i] = d
print("deps joined", sum(d is not None for d in deps_of), "disagree", dup_disagree,
      "t", round(time.time() - t0, 1), flush=True)

KEEP = ("full_name", "module", "keyword", "stmt_source", "proof_source", "value_sep", "is_thm",
        "has_tactic_proof", "file", "char_start", "char_end", "opens", "prefix_source", "source_name", "pp_type")
bounds = np.linspace(0, n, NCHUNK + 1).astype(int)
chunk_of = np.zeros(n, dtype=np.int32)
for k in range(NCHUNK):
    chunk_of[bounds[k]:bounds[k + 1]] = k
cur_chunk, buf = 0, []
mism = 0
ordinal = 0
got = 0


def flush(k, b):
    with open(OUT / f"chunk_{k:02d}.pkl", "wb") as fo:
        pickle.dump(b, fo, protocol=pickle.HIGHEST_PROTOCOL)


with REC.open("r", encoding="utf-8") as fh:
    for line in fh:
        decls = json.loads(line).get("decls") or ()
        for d in decls:
            i = row_of_ord.get(ordinal)
            if i is not None:
                k = int(chunk_of[i])
                while k > cur_chunk:
                    flush(cur_chunk, buf)
                    cur_chunk, buf = cur_chunk + 1, []
                item = {x: d.get(x) for x in KEEP}
                item.update(row=i, ord=ordinal, lib=libs[i], role=roles[i], deps=deps_of[i])
                if d.get("full_name") != names[i] or str(d.get("module") or "") != mods[i]:
                    mism += 1
                buf.append(item)
                got += 1
            ordinal += 1
flush(cur_chunk, buf)
print("records joined", got, "name/module mismatches", mism, "ordinals", ordinal,
      "t", round(time.time() - t0, 1), flush=True)
json.dump({"n_rows": n, "joined": got, "mismatch": mism, "deps_missing": sum(d is None for d in deps_of),
           "dup_disagree": dup_disagree, "nchunk": NCHUNK, "bounds": bounds.tolist()},
          open(OUT / "prep_meta.json", "w"))
