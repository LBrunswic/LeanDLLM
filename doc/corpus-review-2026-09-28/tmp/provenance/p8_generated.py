"""Who wrote what the model reads and writes: slot tokens by the premise's defining family, pipeline
markers in row names and proofs, human-attributed proof tokens, tactic profile by library."""
import json, pickle, re, sys
from collections import Counter, defaultdict
import numpy as np
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader  # noqa: E402

SH = "/data/scmd/shards/corpus_v5c"
D = pickle.load(open("/data/scmd/scratch/v5c-review/tmp/provenance/p1_records.pkl", "rb"))
names, modules, libs, lib_idx = D["names"], D["modules"], D["libs"], D["lib_idx"]
N = len(names)
r = ShardReader(SH, check_geometry=False)
ords = r.decl_ords()
row_of_ord = {int(o): i for i, o in enumerate(ords.tolist())}
res = {}
# ---- (1) slot tokens by defining family of the premise (deps order == slot order) ----
row_key = {(modules[int(o)], names[int(o)]): i for i, o in enumerate(ords.tolist())}
row_deps = {}
with open("/data/scmd/data/v5c/deps_ilean_v5c.jsonl", encoding="utf-8") as fh:
    for line in fh:
        for d in json.loads(line).get("decls") or ():
            i = row_key.get((d["module"], d["full_name"]))
            if i is not None:
                row_deps[i] = d["deps"]
mod_of = {}
for o in range(N):
    mod_of.setdefault(names[o], modules[o])
for path in ("/data/scmd/lean/env_names_v5_mathlib.tsv",):
    with open(path, encoding="utf-8") as fh:
        for ln in fh:
            p = ln.rstrip("\n").split("\t")
            if len(p) == 3:
                mod_of.setdefault(p[0], p[1])
def fam(m):
    top = (m or "").split(".")[0]
    return {"Init": "core", "Std": "core", "Lean": "core"}.get(top, top or "unknown")
pl = np.fromfile(f"{SH}/premise_len.u16", dtype=np.uint16)
plo = np.fromfile(f"{SH}/premise_len.off", dtype=np.int64)
slot_tok = Counter(); slot_n = Counter()
for i, deps in row_deps.items():
    lens = pl[plo[i]:plo[i + 1]]
    for d, ln in zip(deps, lens.tolist()):
        f = fam(mod_of.get(d, ""))
        slot_tok[f] += ln; slot_n[f] += 1
tot = sum(slot_tok.values())
res["slot_tokens_by_premise_family"] = {k: [v, round(v / tot, 4)] for k, v in slot_tok.most_common()}
# ---- (2) pipeline markers in names and proofs; (3) proof tokens in attributed modules ----
attr = set()
txt = open("/data/scmd/lean/library-v4.33.1/flt/ATTRIBUTION.md", encoding="utf-8").read()
for mm in re.finditer(r"\| `((?:P2M/Sol|Definitions)/[^`]+)\.lean` \|", txt):
    attr.add(mm.group(1).replace("/", "."))
prf_off = np.fromfile(f"{SH}/proof.off", dtype=np.int64)
p_len = np.diff(prf_off)
lib_row = np.array([libs[lib_idx[int(o)]] for o in ords.tolist()])
res["proof_tok_in_attributed_modules"] = int(sum(p_len[i] for i, o in enumerate(ords.tolist()) if modules[int(o)] in attr))
res["proof_tok_total"] = int(p_len.sum())
res["proof_tok_mathlib"] = int(p_len[lib_row == "mathlib"].sum())
mk = Counter()
HEX = re.compile(r"_(?:e|v|V)?[0-9a-f]{2,}$")
for i, o in enumerate(ords.tolist()):
    n = names[int(o)]
    lib = lib_row[i]
    if n.startswith("P2MW."):
        mk[(lib, "name starts P2MW.")] += 1
    if re.search(r"(^|\.)P2M[A-Z]\w*", n.replace("P2MW.", "", 1)):
        mk[(lib, "name has a P2M<X> generated namespace")] += 1
    if n.endswith(".solution"):
        mk[(lib, "name ends .solution")] += 1
    if re.search(r"_e\d+$|V\d+$|_probe|_aux\d*$", n):
        mk[(lib, "name has a pipeline suffix (_eNN, VNN, _probe, _auxN)")] += 1
res["name_markers"] = {f"{a}: {b}": c for (a, b), c in sorted(mk.items())}
# proofs mentioning pipeline commands, via the records' own proof_source
pm = Counter()
want = set(row_of_ord)
o = 0
with open("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl", encoding="utf-8") as fh:
    for line in fh:
        for d in json.loads(line).get("decls") or ():
            if o in want:
                ps = d.get("proof_source") or ""
                lib = lib_row[row_of_ord[o]]
                for tag, pat in (("p2m_ command/tactic", "p2m_"), ("P2MW. reference", "P2MW."),
                                 ("native_decide", "native_decide"), ("decide +kernel", "decide +kernel")):
                    if pat in ps:
                        pm[(lib, tag)] += 1
            o += 1
res["proof_markers"] = {f"{a}: {b}": c for (a, b), c in sorted(pm.items())}
# ---- (4) tactic profile by library (atlas) ----
z = np.load(f"{SH}/atlas.npz")
at = json.load(open(f"{SH}/atlas.json"))
L = [at["tables"]["library"][k] for k in z["library"].tolist()]
L = np.array(L)
prof = {}
for lib in sorted(set(L.tolist())):
    m = L == lib
    tot_t = z["n_tactics"][m].sum()
    prof[lib] = {c: round(float(z[c][m].sum() / max(tot_t, 1)), 3) for c in
                 ("n_tac_auto", "n_tac_case", "n_tac_close", "n_tac_have", "n_tac_intro", "n_tac_rw", "n_tac_simp", "n_tac_other")}
    prof[lib]["tactics_per_row_mean"] = round(float(z["n_tactics"][m].mean()), 2)
    prof[lib]["proof_len_p50"] = int(np.median(z["proof_len"][m]))
    prof[lib]["term_mode_frac"] = round(float(z["is_term_mode"][m].mean()), 3)
res["tactic_profile_by_library"] = prof
json.dump(res, open("/data/scmd/scratch/v5c-review/tmp/provenance/p8_generated.json", "w"), indent=1)
print(json.dumps(res, indent=1))
