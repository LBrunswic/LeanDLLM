"""Pass 2 (provenance lane): join every corpus_v5c row to its record through `prov`, and tabulate
attribution, record provenance, duplicate names and pins. Read-only; writes only to scratch."""
import json, pickle, sys, time
from collections import Counter, defaultdict
import numpy as np

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader  # noqa: E402

SH = "/data/scmd/shards/corpus_v5c"
P1 = "/data/scmd/scratch/v5c-review/tmp/provenance/p1_records.pkl"
OUT = "/data/scmd/scratch/v5c-review/tmp/provenance/p2_join.json"
t0 = time.time()
D = pickle.load(open(P1, "rb"))
lines = D["lines"]
names, modules, lib_idx, libs = D["names"], D["modules"], D["lib_idx"], D["libs"]
N = len(names)
# ordinal -> line index
first = np.array([l["first_ord"] for l in lines], dtype=np.int64)
line_of = np.searchsorted(first, np.arange(N), side="right") - 1

r = ShardReader(SH, check_geometry=False)
ords = r.decl_ords()
decls = r.decls
man = json.load(open(f"{SH}/manifest.json"))
res = {"n_rows": len(decls), "n_record_decls": N, "n_record_lines": len(lines)}

# 1. the join itself
res["ords_unique"] = int(len(np.unique(ords)))
res["ords_in_range"] = int(((ords >= 0) & (ords < N)).sum())
name_mismatch = [i for i in range(len(decls)) if names[ords[i]] != decls[i]]
res["name_mismatch"] = len(name_mismatch)
res["name_mismatch_examples"] = [(decls[i], names[ords[i]]) for i in name_mismatch[:5]]
res["row_record_not_thm_or_no_proof"] = int(sum(1 for i in range(len(decls))
                                               if not (D["is_thm"][ords[i]] and D["has_proof"][ords[i]])))

# 2. attribution: record line library vs module prefix vs atlas library
atlas = np.load(f"{SH}/atlas.npz")
at = json.load(open(f"{SH}/atlas.json"))
at_lib = [at["tables"]["library"][k] for k in atlas["library"].tolist()]
PREFIX = {"Mathlib.": "mathlib", "P2M.": "flt_p2m", "Definitions.": "flt_definitions", "Theorems.": "flt_theorems"}
def lib_by_prefix(m):
    for p, s in PREFIX.items():
        if m.startswith(p):
            return s
    return "?:" + m.split(".")[0]
rec_lib = [libs[lib_idx[o]] for o in ords]
mod_lib = [lib_by_prefix(modules[o]) for o in ords]
res["rec_lib_vs_atlas_lib_disagree"] = int(sum(a != b for a, b in zip(rec_lib, at_lib)))
res["rec_lib_vs_module_prefix_disagree"] = int(sum(a != b for a, b in zip(rec_lib, mod_lib)))
res["mod_prefix_counts"] = dict(Counter(mod_lib))
res["rows_by_record_library"] = dict(Counter(rec_lib))
# file path owner check (file field is relative for some sources)
files = D["files"]
def lib_by_file(f):
    f = f.replace("/data/scmd/lean/library-v4.33.1/flt/", "")
    if ".lake/packages/mathlib/" in f or f.startswith("Mathlib/"):
        return "mathlib"
    for p, s in (("P2M/", "flt_p2m"), ("Definitions/", "flt_definitions"), ("Theorems/", "flt_theorems")):
        if f.startswith(p):
            return s
    return "?:" + f[:40]
file_lib = [lib_by_file(files[o]) for o in ords]
res["rec_lib_vs_file_disagree"] = int(sum(a != b for a, b in zip(rec_lib, file_lib)))
res["file_lib_examples_disagree"] = [(files[ords[i]], rec_lib[i]) for i in range(len(decls)) if file_lib[i] != rec_lib[i]][:5]

# 3. pins per library (record line `pin`) vs manifest sources
src_rev = dict(tuple(x) for x in man["extra"]["sources"])
pin_by_lib = defaultdict(Counter)
for o in ords:
    l = lines[line_of[o]]
    pin_by_lib[l["library"]][l["pin"]] += 1
res["pin_by_library_rows"] = {k: dict(v) for k, v in pin_by_lib.items()}
res["manifest_sources"] = src_rev

# 4. record-line provenance, by rows and by lines
prov_rows = defaultdict(Counter)
for o in ords:
    l = lines[line_of[o]]
    key = (l["prov_bin"][:12] + ("/skel" if l["prov_skel"] else "/stock")) if l["has_prov"] else "NO-PROVENANCE"
    prov_rows[l["library"]][key] += 1
res["record_provenance_by_library_rows"] = {k: dict(v) for k, v in prov_rows.items()}
prov_lines = defaultdict(Counter)
for l in lines:
    key = (l["prov_bin"][:12] + ("/skel" if l["prov_skel"] else "/stock")) if l["has_prov"] else "NO-PROVENANCE"
    prov_lines[l["library"]][key] += 1
res["record_provenance_by_library_lines"] = {k: dict(v) for k, v in prov_lines.items()}
opts = defaultdict(Counter)
for l in lines:
    opts[l["library"]][str(l["prov_opts"])] += 1
res["lean_options_by_library_lines"] = {k: dict(v) for k, v in opts.items()}
code = defaultdict(Counter)
for l in lines:
    code[l["library"]][str(l["prov_code"])[:12]] += 1
res["code_sha_by_library_lines"] = {k: dict(v) for k, v in code.items()}
res["manifest_repl_binary_sha256"] = man["extra"]["repl_binary_sha256"]
res["modules_by_library_lines"] = dict(Counter(l["library"] for l in lines))

# 5. duplicate names across the record universe
by_name = defaultdict(list)
for o in range(N):
    by_name[names[o]].append(o)
multi = {n: os_ for n, os_ in by_name.items() if len(set(modules[x] for x in os_)) > 1}
res["names_declared_in_gt1_module"] = len(multi)
res["decls_under_multi_names"] = sum(len(v) for v in multi.values())
pair = Counter()
for n, os_ in multi.items():
    ls = tuple(sorted(set(libs[lib_idx[x]] for x in os_)))
    pair[ls] += 1
res["multi_name_library_sets"] = {"+".join(k): v for k, v in pair.most_common()}
# of multi names, how many have differing pp_type / stmt among declarations carrying one
pp_diff = sum(1 for n, os_ in multi.items() if len(set(D["pp_h"][x] for x in os_ if D["pp_h"][x])) > 1)
st_diff = sum(1 for n, os_ in multi.items() if len(set(D["stmt_h"][x] for x in os_ if D["stmt_h"][x])) > 1)
res["multi_names_pp_type_differs"] = pp_diff
res["multi_names_stmt_differs"] = st_diff
# emitted rows whose own name is multi-declared
row_multi = sum(1 for i in range(len(decls)) if decls[i] in multi)
res["rows_whose_name_is_multi_declared"] = row_multi
keys = Counter((modules[o], names[o]) for o in ords)
res["row_keys_module_name_unique"] = int(sum(1 for k, c in keys.items() if c == 1))
res["row_keys_distinct"] = len(keys)
res["row_names_distinct"] = len(set(decls))
pickle.dump({"multi": {n: v for n, v in multi.items()}}, open("/data/scmd/scratch/v5c-review/tmp/provenance/p2_multi.pkl", "wb"))
res["elapsed_s"] = round(time.time() - t0, 1)
json.dump(res, open(OUT, "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str)[:6000])
