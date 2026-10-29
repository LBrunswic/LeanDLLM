# V-acc v2b: ACC-02 risk bound. Proof irrelevance makes a Prop premise's body matter to the kernel only
# through iota reduction of a LARGE-eliminating Prop inductive whose major premise must be a constructor
# (the 4 transparent rows: Acc.intro x3, And.intro x1). K-like inductives (one constructor, no fields:
# Eq, HEq, True) are rebuilt by the kernel from the type, so their constructor never needs to be real.
# Counts, per row, the never-axiomatised premises reached only through a proof auxiliary that are such
# constructors, plus Acc/WellFounded lemmas.
import collections, json, pickle, sys
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
from scmdb_reader import Database

R = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-acc/out"
P = pickle.load(open(f"{OUT}/proj.pkl", "rb"))
proj, name2c = P["proj"], P["name2c"]
NAMES = [json.loads(l) for l in open(f"{R}/names.jsonl")]
memo_n = {0: ""}


def disp(nid):
    if nid in memo_n:
        return memo_n[nid]
    p, k, part = NAMES[nid - 1][:3]
    s = (disp(p) + "." if p else "") + str(part)
    memo_n[nid] = s
    return s


nlp = {}
with open(f"{R}/constants.jsonl") as fh:
    for line in fh:
        if '"kind":"induct"' in line or '"kind":"rec"' in line:
            c = json.loads(line)
            nlp[disp(c["name"])] = len(c["lparams"])
K_LIKE = {"Eq.refl", "HEq.refl", "True.intro"}


def large_elim_ctor(name):
    ind = name.rsplit(".", 1)[0]
    if ind not in nlp or ind + ".rec" not in nlp:
        return False
    return nlp[ind + ".rec"] > nlp[ind]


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


risk_ctor = collections.Counter()
risk_rows = collections.Counter()
risk_examples = collections.defaultdict(list)
wf_refs = collections.Counter()
wf_rows = set()
rows_at_risk = set()
direct_risk_ctor = collections.Counter()
with open(f"{R}/rows.jsonl") as fh:
    for k, line in enumerate(fh):
        r = json.loads(line)
        prem = r["premises"]
        if not prem:
            continue
        pn = consts_under(r["proof"])
        p_aux = [x for x in (name2c[n] for n in pn) if proj[x][5]]
        PA = set().union(*(reach(x) for x in p_aux)) if p_aux else set()
        for p in prem:
            nm = disp(proj[p][0])
            direct = proj[p][0] in pn
            if proj[p][1] == "ctor" and nm not in K_LIKE and large_elim_ctor(nm):
                if direct:
                    direct_risk_ctor[nm] += 1
                elif p in PA:
                    risk_ctor[nm] += 1
                    rows_at_risk.add(k)
                    if len(risk_examples[nm]) < 4:
                        risk_examples[nm].append(r["name"])
            if not direct and p in PA and (nm.startswith("Acc.") or nm.startswith("WellFounded.")):
                wf_refs[nm] += 1
                wf_rows.add(k)
res = {"large_elim_non_K_ctor_refs_reached_only_via_aux": dict(risk_ctor.most_common()),
       "rows_with_such_a_ctor": len(rows_at_risk),
       "examples": dict(risk_examples),
       "same_ctors_when_direct (axiomatised; 4 rows needed one real)": dict(direct_risk_ctor.most_common(15)),
       "acc_wellfounded_lemmas_reached_only_via_aux": dict(wf_refs.most_common(20)),
       "rows_with_acc_wf_lemma_via_aux": len(wf_rows),
       "rows_with_either": len(rows_at_risk | wf_rows)}
json.dump(res, open(f"{OUT}/v2b_acc02_risk.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
