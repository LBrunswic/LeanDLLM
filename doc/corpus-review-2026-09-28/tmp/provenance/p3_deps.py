"""Pass 3 (provenance lane): each emitted row's deps, read by (module, full_name) exactly as
`--deps-by-module` does; the defining library of every gold slot; the stamp on EVERY deps line; and
the multi-environment names — which record the build's name-keyed `premise_universe` (first record
carrying a pp_type) renders a slot from, against the declaration in the citing row's own module.
Read-only; writes only to scratch."""
import json, pickle, sys, time
from collections import Counter, defaultdict
import numpy as np

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader  # noqa: E402

SH = "/data/scmd/shards/corpus_v5c"
DEPS = "/data/scmd/data/v5c/deps_ilean_v5c.jsonl"
P1 = "/data/scmd/scratch/v5c-review/tmp/provenance/p1_records.pkl"
P2M_ = "/data/scmd/scratch/v5c-review/tmp/provenance/p2_multi.pkl"
OUT = "/data/scmd/scratch/v5c-review/tmp/provenance/p3_deps.json"
NAMES = {"mathlib": "/data/scmd/lean/env_names_v5_mathlib.tsv",
         "flt_p2m": "/data/scmd/lean/env_names_v1.flt_p2m.tsv",
         "flt_definitions": "/data/scmd/lean/env_names_v1.flt_definitions.tsv"}
t0 = time.time()
D = pickle.load(open(P1, "rb"))
multi = pickle.load(open(P2M_, "rb"))["multi"]
names, modules, libs, lib_idx = D["names"], D["modules"], D["libs"], D["lib_idx"]
N = len(names)
r = ShardReader(SH, check_geometry=False)
ords = r.decl_ords()
row_key = {(modules[o], names[o]): i for i, o in enumerate(ords.tolist())}
man = json.load(open(f"{SH}/manifest.json"))
res = {}

# first record (file order) carrying a pp_type, per name: the build's `premise_universe` rule
first_pp = {}
for o in range(N):
    if D["has_pp"][o]:
        n = names[o]
        if n not in first_pp:
            first_pp[n] = o
# declarations per (module, name) among multi names
decl_at = {}
for n, os_ in multi.items():
    for o in os_:
        decl_at[(modules[o], n)] = o

stamps = Counter()
row_deps = {}
n_lines = 0
with open(DEPS, encoding="utf-8") as fh:
    for line in fh:
        n_lines += 1
        rec = json.loads(line)
        stamps[json.dumps(rec.get("deps_stamp"), sort_keys=True)] += 1
        for d in rec.get("decls") or ():
            k = (d["module"], d["full_name"])
            if k in row_key:
                row_deps[row_key[k]] = d.get("deps") or []
res["deps_lines"] = n_lines
res["deps_distinct_stamps"] = len(stamps)
res["deps_stamp"] = json.loads(next(iter(stamps))) if len(stamps) == 1 else list(stamps)
res["stamp_ambient_sha_eq_manifest"] = res["deps_stamp"]["ambient_sha"] == man["extra"]["ambient_sha"] if len(stamps) == 1 else None
res["stamp_occ_sha_eq_manifest"] = res["deps_stamp"]["occurrences_sha"] == man["extra"]["resolved_refs_sha"] if len(stamps) == 1 else None
res["rows_with_deps_record"] = len(row_deps)

# gold-slot count check against the shard's premise_len offsets
plo = np.fromfile(f"{SH}/premise_len.off", dtype=np.int64)
n_slots_shard = int(plo[-1] - plo[0]) if len(plo) else 0
n_slots_deps = sum(len(v) for v in row_deps.values())
res["gold_slots_shard_premise_len"] = n_slots_shard
res["gold_slots_from_deps_records"] = n_slots_deps
per_row_mismatch = 0
for i in range(len(ords)):
    if (plo[i + 1] - plo[i]) != len(row_deps.get(i, ())):
        per_row_mismatch += 1
res["rows_where_slot_count_ne_deps_len"] = per_row_mismatch

# defining library of each gold slot
cited = set()
for v in row_deps.values():
    cited.update(v)
res["distinct_gold_premises"] = len(cited)
mod_of = {}
for o in range(N):
    n = names[o]
    if n in cited and n not in mod_of:
        mod_of[n] = modules[o]
for lib, path in NAMES.items():
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            p = ln.rstrip("\n").split("\t")
            if len(p) == 3 and p[0] in cited and p[0] not in mod_of:
                mod_of[p[0]] = p[1]
def fam(m):
    if not m:
        return "unknown"
    top = m.split(".")[0]
    if top in ("Init", "Std", "Lean"):
        return "core(Init/Std/Lean)"
    if top in ("Mathlib", "P2M", "Definitions", "Theorems", "Batteries", "Aesop", "Qq", "Plausible", "ProofWidgets", "LeanSearchClient", "ImportGraph"):
        return top
    return "other:" + top
slot_fam = Counter()
row_has = Counter()
for i, v in row_deps.items():
    fams = set()
    for d in v:
        f = fam(mod_of.get(d, ""))
        if d.startswith("_private."):
            f = f + "(private)" if f != "unknown" else "private"
        slot_fam[f] += 1
        fams.add(f)
    for f in fams:
        row_has[f] += 1
res["gold_slots_by_defining_family"] = dict(slot_fam.most_common())
res["rows_with_a_slot_of_family"] = dict(row_has.most_common())
res["distinct_premises_unknown_module"] = sum(1 for d in cited if d not in mod_of)
res["unknown_examples"] = [d for d in list(cited) if d not in mod_of][:10]

# multi-environment names cited as gold premises
at = {"slots_citing_multi": 0, "own_module_decl_exists": 0, "first_pp_is_own": 0,
      "first_pp_other_module_same_pp": 0, "first_pp_other_module_diff_pp": 0,
      "no_own_decl": 0, "no_own_decl_candidates_all_same_pp": 0, "no_own_decl_candidates_diff_pp": 0,
      "no_pp_anywhere": 0}
rows_wrongdecl_diff = set()
examples = []
for i, v in row_deps.items():
    rm = modules[int(ords[i])]
    for d in v:
        if d not in multi:
            continue
        at["slots_citing_multi"] += 1
        fp = first_pp.get(d)
        if fp is None:
            at["no_pp_anywhere"] += 1
            continue
        own = decl_at.get((rm, d))
        if own is not None:
            at["own_module_decl_exists"] += 1
            if fp == own:
                at["first_pp_is_own"] += 1
            elif D["pp_h"][fp] == D["pp_h"][own] or not D["pp_h"][own]:
                at["first_pp_other_module_same_pp"] += 1
            else:
                at["first_pp_other_module_diff_pp"] += 1
                rows_wrongdecl_diff.add(i)
                if len(examples) < 8:
                    examples.append({"row": i, "row_decl": names[int(ords[i])], "row_module": rm, "dep": d,
                                     "slot_rendered_from_module": modules[fp]})
        else:
            at["no_own_decl"] += 1
            pps = set(D["pp_h"][o] for o in multi[d] if D["pp_h"][o])
            if len(pps) <= 1:
                at["no_own_decl_candidates_all_same_pp"] += 1
            else:
                at["no_own_decl_candidates_diff_pp"] += 1
at["rows_with_a_wrong_declaration_slot_diff_pp"] = len(rows_wrongdecl_diff)
at["examples"] = examples
res["multi_env_slots"] = at
res["elapsed_s"] = round(time.time() - t0, 1)
json.dump(res, open(OUT, "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str))
