"""Step 1 (splits lane, v5c review): replicate the BUILD's per-name statement dict exactly.

Mirrors scmd/data/cli.py:2474-2506 at 0fc3df9: iterate iter_blocks(records) (is_thm and proof_source),
skip names not emitted, skip a block of a multi-source name whose file is not the winner's
(keep_files, cli.py:2349-2371 / 2492), FIRST block per name wins for decl_files / statements /
pp_statements. Also keeps, per name, the first-wins block's proof_source, module and file, and the
FULL list of (module, file) blocks per emitted name (duplicate-name analysis).

Run from the v5c worktree:
  cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 nice -n 10 \
    ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/splits/s1_statements.py
"""
import json, pickle, sys, time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from scmd.common.paths import load_host_config
from scmd.data.build import target_text
from scmd.data.splits import attribute_sources, owning_source
from scmd.tok.corpus import iter_blocks

SHARD = Path("/data/scmd/shards/corpus_v5c")
RECORDS = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
OUT = Path("/data/scmd/scratch/v5c-review/tmp/splits/s1_statements.pkl")

t0 = time.time()
cfg = load_host_config("node1-v5")
srcs = cfg.lean.sources
print("sources", [(s.name, s.package_root, s.subdir) for s in srcs], flush=True)
decls = (SHARD / "decls.txt").read_text(encoding="utf-8").splitlines()
emitted = set(decls)
print("rows", len(decls), "names", len(emitted), flush=True)

# pass 1: files_all over EVERY iter_blocks block (the build's keep_files input)
files_all: dict[str, set[str]] = {}
for d in iter_blocks(RECORDS):
    files_all.setdefault(d["full_name"], set()).add(d["file"])
print(f"pass1 {time.time()-t0:.0f}s blocks-names {len(files_all)}", flush=True)
owner_all, multi_all = attribute_sources(files_all, srcs)
keep_files = {n: frozenset(f for f in files_all[n] if owning_source(f, srcs).name == owner_all[n])
              for n in multi_all}
print("keep_files names", len(keep_files), "blocks kept", sum(len(v) for v in keep_files.values()),
      flush=True)
del files_all

# pass 2: the build's first-wins dicts, plus every emitted-name block (module, file)
statements, pp, proof, file_of, module_of = {}, {}, {}, {}, {}
blocks_of: dict[str, list[tuple[str, str]]] = {}
for d in iter_blocks(RECORDS):
    name = d["full_name"]
    if name not in emitted:
        continue
    if name in keep_files and d["file"] not in keep_files[name]:
        continue
    blocks_of.setdefault(name, []).append((str(d.get("module") or ""), d["file"]))
    if name not in file_of:
        file_of[name] = d["file"]
        module_of[name] = str(d.get("module") or "")
        statements[name] = target_text(d)
        pp[name] = d.get("pp_type") or ""
        proof[name] = d.get("proof_source") or ""
print(f"pass2 {time.time()-t0:.0f}s statements {len(statements)}", flush=True)
owner = {n: owner_all[n] for n in statements}
# The downstream steps read four part files (the combined pickle was split by hand on the first run;
# this writes the same four directly).
D = OUT.parent
def dump(obj, name):
    with (D / name).open("wb") as fh:
        pickle.dump(obj, fh, protocol=pickle.HIGHEST_PROTOCOL)
dump(statements, "s1_stmts_only.pkl")
dump(pp, "s1_pp_only.pkl")
dump({"proof": proof, "module_of": module_of, "file_of": file_of, "owner": owner}, "s1_proof_meta.pkl")
dump({"blocks_of": blocks_of, "keep_files": {k: sorted(v) for k, v in keep_files.items()},
      "multi_all": {k: list(v) for k, v in multi_all.items()}}, "s1_blocks.pkl")
print(f"wrote s1_*.pkl in {time.time()-t0:.0f}s", flush=True)
