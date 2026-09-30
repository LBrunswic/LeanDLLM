"""(A) cross-source losers by (winner, loser) library under `mathlib_wins` + configured order;
(B) the theorem shims against their own solutions, joined by the atlas `solution_key`;
(C) machine-generated share of rows and tokens by library, and the ATTRIBUTION-listed modules."""
import json, pickle, re, sys
from collections import Counter, defaultdict
import numpy as np
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
from scmd.data.shard import ShardReader  # noqa: E402

SH = "/data/scmd/shards/corpus_v5c"
D = pickle.load(open("/data/scmd/scratch/v5c-review/tmp/provenance/p1_records.pkl", "rb"))
names, modules, libs, lib_idx, files = D["names"], D["modules"], D["libs"], D["lib_idx"], D["files"]
N = len(names)
res = {}

# (A) -------------------------------------------------------------------------------------------
ORDER = ["mathlib", "flt_p2m", "flt_definitions", "flt_theorems"]
def rank(s):
    return (0 if s == "mathlib" else 1, ORDER.index(s), s)
src_of_name = defaultdict(set)
for o in range(N):
    src_of_name[names[o]].add(libs[lib_idx[o]])
multi_src = {n: s for n, s in src_of_name.items() if len(s) > 1}
res["names_declared_by_gt1_source"] = len(multi_src)
pairs = Counter()
loser_blocks = Counter()
loser_examples = defaultdict(list)
for o in range(N):
    n = names[o]
    if n in multi_src and D["is_thm"][o] and D["has_proof"][o]:
        owner = sorted(multi_src[n], key=rank)[0]
        me = libs[lib_idx[o]]
        if me != owner:
            loser_blocks[(owner, me)] += 1
            if len(loser_examples[(owner, me)]) < 3:
                loser_examples[(owner, me)].append((n, modules[o]))
res["loser_blocks_by_winner_loser"] = {f"{a} beats {b}": c for (a, b), c in loser_blocks.most_common()}
res["loser_blocks_total_is_thm_with_proof"] = sum(loser_blocks.values())
res["loser_examples"] = {f"{a} beats {b}": v for (a, b), v in loser_examples.items()}
for n, s in multi_src.items():
    if "mathlib" in s:
        res.setdefault("mathlib_collisions", []).append((n, sorted(s), sorted(set(modules[o] for o in range(0)))))

# (B) -------------------------------------------------------------------------------------------
r = ShardReader(SH, check_geometry=False)
at = json.load(open(f"{SH}/atlas.json"))
z = np.load(f"{SH}/atlas.npz")
role = z["role"]; skey = z["solution_key"]
keys = at["tables"]["solution_key"]
shim_rows = np.where(role == 3)[0]
sol_rows = np.where(role == 1)[0]
sol_of_key = {}
for i in sol_rows.tolist():
    sol_of_key.setdefault(int(skey[i]), []).append(i)
tok_off = np.fromfile(f"{SH}/target.off", dtype=np.int64)
prf_off = np.fromfile(f"{SH}/proof.off", dtype=np.int64)
plo = np.fromfile(f"{SH}/premise_len.off", dtype=np.int64)
T = np.memmap(f"{SH}/target.u16", dtype=np.uint16, mode="r")
P = np.memmap(f"{SH}/proof.u16", dtype=np.uint16, mode="r")
from scmd.tok.pure import PureTokenizer  # noqa: E402
tok = PureTokenizer.from_artifact("ms16k")
def dec(ids):
    out, run = [], []
    for t in ids:
        t = int(t)
        if t >= 16384:
            if run:
                out.append(tok.decode_codec(run)); run = []
            out.append(f"⟦P{t-16384}⟧")
        else:
            run.append(t)
    if run:
        out.append(tok.decode_codec(run))
    return tok.codec.decode("".join(out))
proof_forms = Counter()
nbase = Counter()
same_target_body = 0; paired = 0; unpaired = 0
ex = []
for i in shim_rows.tolist():
    pf = dec(P[prf_off[i]:prf_off[i + 1]])
    proof_forms[re.sub(r"⟦P\d+⟧", "⟦P⟧", " ".join(pf.split()))] += 1
    nbase[int(plo[i + 1] - plo[i])] += 1
    k = int(skey[i])
    if k in sol_of_key:
        paired += 1
        j = sol_of_key[k][0]
        a = dec(T[tok_off[i]:tok_off[i + 1]]); b = dec(T[tok_off[j]:tok_off[j + 1]])
        # drop the leading own name (the target names itself) and compare the rest
        a_body = a.split(" ", 1)[1] if " " in a else a
        b_body = b.split(" ", 1)[1] if " " in b else b
        if " ".join(a_body.split()) == " ".join(b_body.split()):
            same_target_body += 1
        elif len(ex) < 4:
            ex.append({"shim": r.decls[i], "shim_target": a[:300], "sol": r.decls[j], "sol_target": b[:300]})
    else:
        unpaired += 1
res["shim_rows"] = int(len(shim_rows))
res["shim_proof_forms_top"] = proof_forms.most_common(5)
res["shim_base_size_hist"] = dict(sorted(nbase.items())[:12])
res["shim_paired_with_solution_row"] = paired
res["shim_unpaired"] = unpaired
res["shim_target_body_identical_to_solution_target_body"] = same_target_body
res["shim_target_mismatch_examples"] = ex

# (C) -------------------------------------------------------------------------------------------
ords = r.decl_ords()
lib_row = np.array([lib_idx[int(o)] for o in ords.tolist()])
pl = np.fromfile(f"{SH}/premise_len.u16", dtype=np.uint16)
pcum = np.concatenate([[0], np.cumsum(pl.astype(np.int64))])
slot_tok = pcum[plo[1:]] - pcum[plo[:-1]]
t_len = np.diff(tok_off); p_len = np.diff(prf_off)
tot = {"rows": len(ords), "target_tok": int(t_len.sum()), "proof_tok": int(p_len.sum()), "slot_tok": int(slot_tok.sum())}
by = {}
for li, name in enumerate(libs):
    m = lib_row == li
    by[name] = {"rows": int(m.sum()), "target_tok": int(t_len[m].sum()), "proof_tok": int(p_len[m].sum()),
                "slot_tok": int(slot_tok[m].sum())}
res["totals"] = tot
res["by_library"] = by
# ATTRIBUTION-listed modules
txt = open("/data/scmd/lean/library-v4.33.1/flt/ATTRIBUTION.md", encoding="utf-8").read()
secs = re.split(r"\n(?=## )", txt)
attr = {}
for s in secs:
    head = s.splitlines()[0]
    for line in s.splitlines():
        mm = re.match(r"\| `((?:P2M/Sol|Definitions)/[^`]+)\.lean` \| ([^|]+)\|", line)
        if mm:
            mod = mm.group(1).replace("/", ".")
            attr.setdefault(mod, []).append((head[:12], mm.group(2).strip()[:40]))
mod_row = Counter(modules[int(o)] for o in ords.tolist())
res["attributed_modules"] = len(attr)
res["attributed_modules_present_in_corpus"] = sum(1 for m in attr if m in mod_row)
res["rows_in_attributed_modules"] = sum(mod_row.get(m, 0) for m in attr)
whole = [m for m, v in attr.items() if any("whole file" in x[1] for x in v)]
res["rows_in_whole_file_attributed_modules"] = sum(mod_row.get(m, 0) for m in whole)
res["rows_in_attributed_by_tree"] = {t: sum(mod_row.get(m, 0) for m in attr if m.startswith(t))
                                     for t in ("P2M.Sol", "Definitions")}
json.dump(res, open("/data/scmd/scratch/v5c-review/tmp/provenance/p7_sources.json", "w"), indent=1, default=str)
print(json.dumps(res, indent=1, default=str)[:7000])
