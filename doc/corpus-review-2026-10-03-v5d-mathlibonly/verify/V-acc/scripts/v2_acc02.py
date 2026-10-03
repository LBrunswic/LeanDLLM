# V-acc v2: ACC-02 re-derived. For every row: the premises occurring as const nodes in the proof DAG
# ("direct", what Verify.lean's `v.replace` can reach) against the KERNEL's own per-row n_axiomatised
# (the roundtrip stage's sufficiency.jsonl, copied read-only from the remote build). Every indirect
# premise is attributed: reached through an internal auxiliary of the proof, or statement-only.
# A seeded sample of 400 rows is re-walked with the reader's own Database.const_names and printed.
import collections, json, pickle, random, re, sys, time

sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
from scmdb_reader import Database

R = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-acc/out"
P = pickle.load(open(f"{OUT}/proj.pkl", "rb"))
proj, name2c = P["proj"], P["name2c"]
NAMES = [json.loads(l) for l in open(f"{R}/names.jsonl")]


def disp(nid):
    out = []
    while nid:
        p, k, part = NAMES[nid - 1][:3]
        out.append(str(part))
        nid = p
    return ".".join(reversed(out))


def last(nid):
    return str(NAMES[nid - 1][2])


kern = {}
for l in open(f"{OUT}/remote_sufficiency.jsonl"):
    r = json.loads(l)
    kern[r["target"]] = r

db = Database(R)
tag, F0, F1, F2, F3 = db.tag, db.F[0], db.F[1], db.F[2], db.F[3]


def consts_under(root):
    seen, st, cn = set(), [root], set()
    while st:
        v = st.pop()
        if v in seen:
            continue
        seen.add(v)
        t = tag[v]
        if t == 2:
            cn.add(F0[v])
        elif t == 3:
            st.append(F0[v]); st.append(F1[v])
        elif t == 4 or t == 5:
            st.append(F2[v]); st.append(F3[v])
        elif t == 6:
            st.append(F1[v]); st.append(F2[v]); st.append(F3[v])
        elif t == 9:
            st.append(F1[v])
        elif t == 10:
            st.append(F2[v])
    return cn


memo = {}


def reach(x):
    """non-internal constants an internal auxiliary x reaches, through internals (its Lean refs)"""
    if x in memo:
        return memo[x]
    acc, seen, st = set(), {x}, list(proj[x][12])
    while st:
        r = st.pop()
        if r in seen:
            continue
        seen.add(r)
        if proj[r][5]:
            st.extend(proj[r][12])
        else:
            acc.add(r)
    memo[x] = frozenset(acc)
    return memo[x]


def auxkind(x):
    s = last(proj[x][0])
    s = re.sub(r"\d+", "N", s)
    return s


rng = random.Random(20261004)
SAMPLE = set(rng.sample(range(254161), 400))
LANE_EX = {"AbsolutelyContinuousOnInterval.neg", "Algebra.commute_of_mem_adjoin_singleton_of_commute",
           "AlgebraicGeometry.Scheme.Pullback.t_snd"}

tot = collections.Counter()
mism = []
cls_ref = collections.Counter()          # indirect premise references by class
side_ref = collections.Counter()         # indirect refs by the builder's side field
cls_vs_side = collections.Counter()
aux_kind_ref = collections.Counter()     # aux kinds through which proof-side indirect premises are reached
ind_kind = collections.Counter()         # kernel kind of proof-side indirect premises
ind_ctor = collections.Counter()         # constructor premises reached only through auxiliaries
ind_ctor_rows = collections.defaultdict(list)
dir_ctor = collections.Counter()
rows_with_ind = 0
rows_with_proofaux_ind = 0
sample_out = []
transparent_check = []
reader_vs_mine_mismatch = 0
t0 = time.time()
with open(f"{R}/rows.jsonl") as fh:
    for k, line in enumerate(fh):
        r = json.loads(line)
        prem = r["premises"]
        if not prem:
            tot["rows_no_premise"] += 1
        pn = consts_under(r["proof"])
        sn = consts_under(r["statement"])
        direct = [p for p in prem if proj[p][0] in pn]
        dset = set(direct)
        indirect = [p for p in prem if p not in dset]
        kr = kern[r["name"]]
        exp = len(direct)
        tr = kr.get("transparent")
        if tr:
            # the kept premise is left real; is it a direct one?
            kept = [p for p in prem if disp(proj[p][0]) in tr]
            exp -= sum(1 for p in kept if p in dset)
            transparent_check.append({"row": k, "name": r["name"], "n_premises_row": len(prem),
                                      "kernel_n_premises": kr["n_premises"], "kernel_n_ax": kr["n_axiomatised"],
                                      "direct": len(direct), "kept": tr,
                                      "kept_is_direct": [p in dset for p in kept]})
        else:
            if kr["n_premises"] != len(prem):
                tot["kernel_n_premises_differs"] += 1
        if exp != kr["n_axiomatised"]:
            mism.append((k, r["name"], len(prem), len(direct), kr["n_axiomatised"]))
        tot["premise_refs"] += len(prem)
        tot["direct_refs"] += len(direct)
        tot["indirect_refs"] += len(indirect)
        if indirect:
            rows_with_ind += 1
        side = {x: s for x, _, s in r["references"]}
        p_aux = [x for x in (name2c[n] for n in pn) if proj[x][5]]
        s_aux = [x for x in (name2c[n] for n in sn) if proj[x][5]]
        PA = set().union(*(reach(x) for x in p_aux)) if p_aux else set()
        SA = set().union(*(reach(x) for x in s_aux)) if s_aux else set()
        any_pa = False
        detail = []
        for p in indirect:
            if p in PA:
                c = "proof_aux"
                any_pa = True
                kinds = sorted({auxkind(x) for x in p_aux if p in reach(x)})
                for kk in kinds:
                    aux_kind_ref[kk] += 1
                ind_kind[proj[p][1]] += 1
                if proj[p][1] == "ctor":
                    nm = disp(proj[p][0])
                    ind_ctor[nm] += 1
                    if len(ind_ctor_rows[nm]) < 5:
                        ind_ctor_rows[nm].append(r["name"])
            elif proj[p][0] in sn or p in SA:
                c = "statement_only"
                kinds = []
            else:
                c = "unexplained"
                kinds = []
            cls_ref[c] += 1
            side_ref[side.get(p)] += 1
            cls_vs_side[(c, side.get(p))] += 1
            if k in SAMPLE or r["name"] in LANE_EX:
                detail.append([disp(proj[p][0]), c, kinds, proj[p][1]])
        for p in direct:
            if proj[p][1] == "ctor":
                dir_ctor[disp(proj[p][0])] += 1
        rows_with_proofaux_ind += any_pa
        if k in SAMPLE or r["name"] in LANE_EX:
            rd = {db.F[0][v] for v in db.reachable(r["proof"]) if db.tag[v] == 2}
            rc = db.const_names(r["proof"])
            if rd != pn or rc != pn:
                reader_vs_mine_mismatch += 1
            sample_out.append({"row": k, "name": r["name"], "in_seeded_sample": k in SAMPLE,
                               "n_premises": len(prem), "direct": len(direct), "indirect": len(indirect),
                               "kernel_n_axiomatised": kr["n_axiomatised"], "kernel_n_premises": kr["n_premises"],
                               "match": exp == kr["n_axiomatised"], "indirect_detail": detail})
        if k % 50000 == 0:
            print(k, round(time.time() - t0, 1), flush=True)

res = {
    "rows": k + 1,
    "totals": dict(tot),
    "rows_with_indirect": rows_with_ind,
    "rows_with_proof_aux_indirect": rows_with_proofaux_ind,
    "kernel_sum_n_axiomatised": sum(x["n_axiomatised"] for x in kern.values()),
    "per_row_mismatches_vs_kernel": len(mism),
    "mismatch_examples": mism[:20],
    "transparent_rows": transparent_check,
    "indirect_by_class": dict(cls_ref),
    "indirect_by_builder_side": {str(a): b for a, b in side_ref.items()},
    "class_vs_side": {f"{a}|{b}": v for (a, b), v in cls_vs_side.items()},
    "proof_aux_indirect_by_aux_kind": dict(aux_kind_ref.most_common(40)),
    "proof_aux_indirect_by_kernel_kind": dict(ind_kind),
    "proof_aux_indirect_constructors": dict(ind_ctor.most_common(60)),
    "proof_aux_indirect_constructor_examples": {k_: v for k_, v in ind_ctor_rows.items() if k_ in dict(ind_ctor.most_common(25))},
    "direct_constructors_top": dict(dir_ctor.most_common(25)),
    "sample_size": len(SAMPLE),
    "sample_reader_vs_mine_mismatch": reader_vs_mine_mismatch,
    "sample_kernel_mismatch": sum(1 for s in sample_out if not s["match"]),
    "wall_s": round(time.time() - t0, 1),
}
json.dump(res, open(f"{OUT}/v2_acc02.json", "w"), indent=1)
with open(f"{OUT}/v2_acc02_sample.jsonl", "w") as fh:
    for s in sample_out:
        fh.write(json.dumps(s, ensure_ascii=False) + "\n")
print(json.dumps({k_: v for k_, v in res.items() if k_ not in ("proof_aux_indirect_constructor_examples",)}, indent=1, ensure_ascii=False)[:6000])
